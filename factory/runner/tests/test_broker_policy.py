"""Actual trusted Node planner and SQLite against a synthetic GitHub world."""
from contextlib import nullcontext
import copy
import json
from pathlib import Path
import shutil
import tempfile
import unittest
import uuid
from urllib.parse import urlsplit
from support import Clock
from factory_runner.ledger import Ledger,Conflict
from factory_runner.github_broker import Broker,Forbidden
from factory_runner.broker_policy import BrokerPolicy
from factory_runner.contracts import digest


class World:
    def __init__(self):
        self.issue={'number':1,'id':100,'user':{'id':7},'title':'Scoped fixture','body':'Owner task','state':'open','labels':[{'name':'Ideas'}]}
        self.events=[{'id':1,'event':'labeled','label':{'name':'Ideas'},'actor':{'id':7},'created_at':'2026-01-01T00:00:00Z'}]
        self.comments=[];self.pulls=[];self.writes=[]
    def bounded(self,*args):return nullcontext()
    def request(self,method,path,body=None):
        parsed=urlsplit(path)
        if method=='GET':
            value=next((p for p in self.pulls if p['number']==int(parsed.path.split('/')[-1])),None) if parsed.path.startswith('pulls/') else self.comments if parsed.path.endswith('/comments') else self.events if parsed.path.endswith('/events') else self.pulls if parsed.path=='pulls' else self.issue
            return 200,copy.deepcopy(value)
        self.writes.append((method,path,copy.deepcopy(body)))
        if method=='POST' and path=='pulls':
            pr={'id':300,'number':3,**body,'user':{'id':self.issue['user']['id']},'head':{'ref':body['head'],'sha':self.pushed_sha,'repo':{'full_name':self.repository}},'base':{'ref':body['base'],'repo':{'full_name':self.repository}},'state':'open','merged':False,'merged_at':None,'created_at':'2026-11-27T12:00:00Z'}
            self.pulls.append(pr);return 201,copy.deepcopy(pr)
        if method=='POST' and path.endswith('/labels'):
            for name in body['labels']:
                if name not in [l['name'] for l in self.issue['labels']]:
                    self.issue['labels'].append({'name':name})
                    self.events.append({'id':max([e['id'] for e in self.events]+[0])+1,'event':'labeled','label':{'name':name},'actor':self.issue['user'],'created_at':'2026-11-27T13:00:00Z'})
            return 200,copy.deepcopy(self.issue['labels'])
        if method=='DELETE':
            from urllib.parse import unquote
            name=unquote(path.rsplit('/',1)[-1]);self.events.append({'id':max([e['id'] for e in self.events]+[0])+1,'event':'unlabeled','label':{'name':name},'actor':self.issue['user'],'created_at':'2026-11-27T13:00:00Z'});self.issue['labels']=[l for l in self.issue['labels'] if l['name']!=name]
            return 200,copy.deepcopy(self.issue['labels'])
        if path.endswith('/comments'):
            c={'id':max([c['id'] for c in self.comments]+[0])+1,'user':{'id':7},'body':body['body'],'created_at':getattr(self,'comment_time','2026-01-02T00:00:00Z'),'updated_at':getattr(self,'comment_time','2026-01-02T00:00:00Z')}
            c['user']['id']=self.issue['user']['id'];self.comments.append(c);return 201,copy.deepcopy(c)
        raise AssertionError('unknown synthetic write')


class LivePolicy(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
        self.ledger=Ledger(self.root/'db',Clock());self.world=World()
        self.policy=BrokerPolicy(self.ledger,'test/fixture',7,self.world,script=str(Path('factory/scripts/broker-policy.cjs').resolve()),node=shutil.which('node'))
        self.broker=Broker(self.ledger,'test/fixture',7,self.world,authorize=self.policy,write_ready=lambda:True)
        source={'title':'Scoped fixture','body':'Owner task','owner_comments':[]}
        self.source=digest(json.dumps(source,ensure_ascii=False,separators=(',',':')))
    def req(self,op='add_state',args=None,guard='refine:fixture'):
        return {'contract_version':2,'request_id':str(uuid.uuid4()),'repository':'test/fixture','operation':op,
            'arguments':args or {'issue_number':1,'from_state':'Ideas','to_state':'Refining'},
            'effect':{'guard_execution_id':guard,'source_digest':self.source}}
    def test_fresh_refinement_add_remove_have_distinct_effects_and_hold_competing_guard(self):
        self.assertEqual(self.broker.execute(self.req(),role='orchestrator')['state'],'confirmed')
        remove=self.req('remove_state');self.assertEqual(self.broker.execute(remove,role='orchestrator')['state'],'confirmed')
        self.assertEqual([v['name'] for v in self.world.issue['labels']],['Refining'])
        with self.assertRaises(Forbidden):self.broker.execute(self.req(guard='refine:other'),role='orchestrator')
        self.assertEqual(len(self.world.writes),2)
    def test_unresolved_issue_ownership_does_not_block_another_issue(self):
        other=World();other.issue['number']=2
        original=self.world.request
        def request(method,path,body=None):
            if path.startswith('issues/2'):
                return other.request(method,path.replace('issues/2','issues/1',1),body)
            return original(method,path,body)
        self.world.request=request
        self.broker.execute(self.req(),role='orchestrator')
        second=self.req(args={'issue_number':2,'from_state':'Ideas','to_state':'Refining'},guard='refine:other-issue')
        self.assertEqual(self.broker.execute(second,role='orchestrator')['state'],'confirmed')
        self.assertEqual(len(other.writes),1)
        with self.assertRaises(Forbidden):
            self.broker.execute(self.req(guard='track:competing-issue-1'),role='orchestrator')
        self.assertEqual(len(self.world.writes),1)

    def _provider_failure_notice(self,guard='refine:fixture'):
        plan=self.policy._latest('broker_guard',guard)['plan']
        return ('<!-- factory:refinement-failure:v1 '+plan['meta']['source_key']+' '+guard+' -->\n'
                'Refinement could not complete: Gemini returned 503 UNAVAILABLE on all three primary attempts and the single fallback attempt. No refinement was published.\n\n'
                'A later scheduled poll can retry this task from Ideas; initial task approval remains yours.\n\n'
                'Refinement source: '+plan['meta']['source_key'])

    def _enter_refinement(self):
        self.broker.execute(self.req(),role='orchestrator')
        self.broker.execute(self.req('remove_state'),role='orchestrator')

    def test_provider_failure_completes_only_its_confirmed_lease_and_allows_next_issue(self):
        self._enter_refinement()
        body=self._provider_failure_notice()
        result=self.broker.execute(self.req('post_comment',{'issue_number':1,'purpose':'failure','body':body}),role='orchestrator')
        self.assertEqual(result['state'],'confirmed')
        for op in ('add_state','remove_state'):
            self.assertEqual(self.broker.execute(self.req(op,{'issue_number':1,'from_state':'Refining','to_state':'Ideas'}),role='orchestrator')['state'],'confirmed')
        lease=self.policy._latest('broker_guard_lease','test/fixture:1')
        self.assertEqual(lease,{'owner':'refine:fixture','state':'completed'})
        self.assertEqual([v['name'] for v in self.world.issue['labels']],['Ideas'])
        # A later scheduled execution can refine the returned Ideas issue normally.
        self.assertEqual(self.broker.execute(self.req(guard='refine:next'),role='orchestrator')['state'],'confirmed')
        self.broker.execute(self.req('remove_state',guard='refine:next'),role='orchestrator')
        # Prior-cycle notices cannot authorize this cycle's failure transition.
        with self.assertRaises(Forbidden):
            self.policy(self.req(args={'issue_number':1,'from_state':'Refining','to_state':'Ideas'},guard='refine:next'))
        next_body=self._provider_failure_notice('refine:next');self.assertNotEqual(body,next_body)
        self.broker.execute(self.req('post_comment',{'issue_number':1,'purpose':'failure','body':next_body},guard='refine:next'),role='orchestrator')
        for op in ('add_state','remove_state'):
            self.broker.execute(self.req(op,{'issue_number':1,'from_state':'Refining','to_state':'Ideas'},guard='refine:next'),role='orchestrator')
        self.assertEqual(self.policy._latest('broker_guard_lease','test/fixture:1'),{'owner':'refine:next','state':'completed'})
        self.assertEqual(len(self.world.comments),2)

    def test_provider_failure_refuses_arbitrary_notice_and_replay(self):
        self._enter_refinement();body=self._provider_failure_notice()
        with self.assertRaises(Forbidden):
            self.broker.execute(self.req('post_comment',{'issue_number':1,'purpose':'failure','body':'arbitrary'}),role='orchestrator')
        # A denied effect is not silently discarded from this execution.
        with self.assertRaises(Conflict):
            self.broker.execute(self.req('post_comment',{'issue_number':1,'purpose':'failure','body':body}),role='orchestrator')

    def test_provider_failure_refuses_changed_source(self):
        self._enter_refinement();body=self._provider_failure_notice()
        self.world.issue['body']='Owner changed the task'
        with self.assertRaises(Forbidden):
            self.broker.execute(self.req('post_comment',{'issue_number':1,'purpose':'failure','body':body}),role='orchestrator')
        self.assertEqual(len(self.world.writes),2)

    def test_provider_failure_refuses_unconfirmed_entry_or_competing_owner(self):
        self.broker.execute(self.req(),role='orchestrator')
        with self.assertRaises(Forbidden):
            self.broker.execute(self.req('post_comment',{'issue_number':1,'purpose':'failure','body':self._provider_failure_notice()}),role='orchestrator')
        with self.assertRaises(Forbidden):
            self.broker.execute(self.req('post_comment',{'issue_number':1,'purpose':'failure','body':'unknown'},guard='refine:foreign'),role='orchestrator')
        self.assertEqual(len(self.world.writes),1)

    def test_provider_failure_refuses_edited_notice_before_ideas(self):
        self._enter_refinement()
        self.broker.execute(self.req('post_comment',{'issue_number':1,'purpose':'failure','body':self._provider_failure_notice()}),role='orchestrator')
        self.world.comments[0]['updated_at']='2026-01-03T00:00:00Z'
        with self.assertRaises(Forbidden):
            self.broker.execute(self.req(args={'issue_number':1,'from_state':'Refining','to_state':'Ideas'}),role='orchestrator')
        self.assertEqual(len(self.world.writes),3)

    def test_provider_failure_refuses_unknown_write_even_without_posted_output(self):
        self._enter_refinement()
        request=self.req('post_comment',{'issue_number':1,'purpose':'refinement','body':'unknown'})
        with self.ledger.tx() as c:
            self.policy._event(c,'broker_intent',request['request_id'],{'request':request})
            self.policy._event(c,'broker_request',request['request_id'],{'state':'unknown'})
        with self.assertRaises(Forbidden):
            self.broker.execute(self.req('post_comment',{'issue_number':1,'purpose':'failure','body':self._provider_failure_notice()}),role='orchestrator')
        self.assertEqual(len(self.world.writes),2)

    def _failed_refinement_recovery(self):
        from factory_runner.refinement_recovery import recover_refinement_lease as recover
        self.broker.execute(self.req(guard='refine:21'), role='orchestrator')
        self.broker.execute(self.req('remove_state', guard='refine:21'), role='orchestrator')
        # Owner has returned the unpublished task to Ideas after inspecting failure.
        self.world.issue['labels'] = [{'name': 'Ideas'}]
        meta = {'writers': [], 'workflows': [{'active': False, 'activeVersionId': None}] * 4,
                'failed': [{'id': 21, 'status': 'error'}, {'id': 24, 'status': 'error'}],
                'rows': [{'key': 'global', 'busy': 1, 'execution_id': '24', 'issue_number': 1}]}
        return recover, meta

    def test_explicit_refinement_recovery_preserves_history_and_allows_fresh_entry(self):
        recover, meta = self._failed_refinement_recovery()
        report = recover(self.policy, meta, 1, '21', '24', 'Owner reviewed stopped runs')
        self.assertFalse(report['lease_retired'])
        self.assertEqual(self.policy._latest('broker_guard_lease', 'test/fixture:1')['state'], 'active')
        report = recover(self.policy, meta, 1, '21', '24', 'Owner reviewed stopped runs', True)
        self.assertTrue(report['lease_retired'])
        self.assertEqual(len(self.world.writes), 2)
        self.assertEqual(self.policy._latest('broker_guard', 'refine:21')['kind'], 'retired')
        self.assertEqual(self.ledger.evidence_history('broker_guard', 'refine:21')[0]['body']['kind'], 'refine')
        with self.assertRaises(Forbidden):
            self.policy(self.req(guard='refine:21'))
        self.assertEqual(self.policy._latest('broker_guard_lease', 'test/fixture:1')['state'], 'abandoned')
        self.assertEqual(self.broker.execute(self.req(guard='refine:25'), role='orchestrator')['state'], 'confirmed')

    def test_refinement_recovery_refuses_writers_changed_source_and_published_output(self):
        recover, meta = self._failed_refinement_recovery()
        for change in ('writer', 'active', 'source', 'published', 'guard', 'owner'):
            with self.subTest(change=change):
                m = copy.deepcopy(meta); original = copy.deepcopy(self.world.issue)
                if change == 'writer': m['writers'] = [{'id': 25}]
                if change == 'active': m['workflows'][0]['active'] = True
                if change == 'source': self.world.issue['body'] = 'Changed owner scope'
                if change == 'published': self.world.comments = [{'id': 99, 'body': '<!-- factory:refinement output -->'}]
                if change == 'guard': m['rows'][0]['busy'] = 0
                with self.assertRaises(Forbidden):
                    recover(self.policy, m, 1, '21', '24', '' if change == 'owner' else 'Owner reviewed', True)
                self.world.issue = original; self.world.comments = []
                self.assertEqual(self.policy._latest('broker_guard_lease', 'test/fixture:1')['state'], 'active')
        self.assertEqual(len(self.world.writes), 2)

    def test_refinement_recovery_refuses_uncertain_effect(self):
        recover, meta = self._failed_refinement_recovery()
        request = self.req('post_comment', {'issue_number': 1, 'purpose': 'refinement', 'body': 'unknown'}, guard='refine:21')
        with self.ledger.tx() as c:
            self.policy._event(c, 'broker_request', request['request_id'],
                               {'request_id': request['request_id'], 'effect': request['effect'], 'state': 'unknown'})
        with self.assertRaises(Forbidden):
            recover(self.policy, meta, 1, '21', '24', 'Owner reviewed', True)
        self.assertEqual(self.policy._latest('broker_guard_lease', 'test/fixture:1')['state'], 'active')

    def test_owner_or_source_change_is_denied_before_mutation(self):
        for kind in ('owner','source'):
            with self.subTest(kind=kind):
                self.setUp()
                if kind=='owner':self.world.issue['user']['id']=8
                else:self.world.issue['body']='Changed scope'
                with self.assertRaises(Forbidden):self.broker.execute(self.req(),role='orchestrator')
                self.assertEqual(self.world.writes,[])
    def test_initial_approval_and_guard_without_entry_are_denied(self):
        with self.assertRaises(Forbidden):self.broker.execute(self.req(args={'issue_number':1,'from_state':'Ideas','to_state':'Approved'}),role='orchestrator')
        with self.assertRaises(Forbidden):self.broker.execute(self.req('post_comment',{'issue_number':1,'purpose':'refinement','body':'arbitrary'}),role='orchestrator')
        self.assertEqual(self.world.writes,[])

    def test_raw_github_metadata_does_not_exhaust_closed_policy_evidence(self):
        self.world.pulls=[{'id':i,'number':i,'unrelated_repository_metadata':'x'*70000} for i in range(1,6)]
        self.world.issue['unrelated_repository_metadata']='x'*300000
        snapshot=self.policy._snapshot(1)
        self.assertNotIn('unrelated_repository_metadata',snapshot['issue'])
        self.assertEqual(snapshot['pulls'],[{'id':i,'number':i} for i in range(1,6)])
        self.assertEqual(self.broker.execute(self.req(),role='orchestrator')['state'],'confirmed')
        self.assertEqual(len(self.world.writes),1)

    def test_large_relevant_source_is_still_refused_before_any_write(self):
        self.world.comments=[{'id':1,'body':'x'*300000,'user':{'id':7}}]
        with self.assertRaises(Forbidden):self.broker.execute(self.req(),role='orchestrator')
        self.assertEqual(self.world.writes,[])
    def test_partial_transition_with_changed_source_does_not_continue(self):
        self.broker.execute(self.req(),role='orchestrator');self.world.issue['title']='Changed'
        with self.assertRaises(Forbidden):self.broker.execute(self.req('remove_state'),role='orchestrator')
        self.assertEqual(len(self.world.writes),1)

    def test_full_refinement_publication_and_guard_completion(self):
        self.broker.execute(self.req(),role='orchestrator');self.broker.execute(self.req('remove_state'),role='orchestrator')
        plan=self.policy._latest('broker_guard','refine:fixture')['plan'];meta=plan['meta']
        values={'goal':'Scoped fixture','rationale':'Synthetic policy test','constraints_list':'- Preserve scope.','acceptance_criteria_list':'- [ ] Test fixture.','questions_list':'- None supplied.',
            'issue_url':'https://github.com/test/fixture/issues/1','source_key':meta['source_key'],'source_digest':meta['source_digest'],'captured_comment_ids':'none','prompt_version':'v3','template_version':'v1'}
        body=Path('factory/templates/task.md').read_text()
        for key,value in values.items():body=body.replace('{{'+key+'}}',value)
        body+='\nModel: synthetic\nUsage: {}\n'
        comment='<!-- factory:refinement:v1 '+json.dumps({**meta,'content_sha256':digest(body)},separators=(',',':'))+' -->\n'+body
        self.assertEqual(self.broker.execute(self.req('post_comment',{'issue_number':1,'purpose':'refinement','body':comment}),role='orchestrator')['state'],'confirmed')
        for op in ('add_state','remove_state'):
            self.assertEqual(self.broker.execute(self.req(op,{'issue_number':1,'from_state':'Refining','to_state':'Ready for approval'}),role='orchestrator')['state'],'confirmed')
        lease=self.policy._latest('broker_guard_lease','test/fixture:1');self.assertEqual(lease['state'],'completed')
        self.assertEqual([v['name'] for v in self.world.issue['labels']],['Ready for approval'])

    def test_reserved_building_write_uses_independent_approval_and_pending_intent(self):
        import subprocess
        from factory_runner.contracts import attempt_uuid
        data=subprocess.check_output([shutil.which('node'),'-e',"const f=require('./factory/tests/task-fixture.cjs');console.log('DATA:'+JSON.stringify({issue:f.issue,comment:f.comment,events:f.events,payload:f.input.payload}));"],timeout=10).decode()
        fixture=json.loads(data.rsplit('DATA:',1)[1]);p=fixture['payload'];p['contract_version']=2
        self.world.issue=fixture['issue'];self.world.comments=[fixture['comment']];self.world.events=fixture['events']
        self.policy=BrokerPolicy(self.ledger,p['repository'],p['owner_author_id'],self.world,script=str(Path('factory/scripts/broker-policy.cjs').resolve()),node=shutil.which('node'))
        self.broker=Broker(self.ledger,p['repository'],p['owner_author_id'],self.world,authorize=self.policy,write_ready=lambda:True)
        id=attempt_uuid(p);self.ledger.reserve(id,p);self.ledger.effect(id,'building',{'phase':'intent','content':{'state':'Building'},'external':None})
        req={'contract_version':2,'request_id':str(uuid.uuid4()),'repository':p['repository'],'operation':'add_state',
            'arguments':{'issue_number':23,'from_state':'Approved','to_state':'Building'},'effect':{'attempt_id':id,'generation':1,'source_digest':p['source']['source_digest']}}
        self.assertEqual(self.broker.execute(req,role='orchestrator')['state'],'confirmed')
        self.world.issue['title']='Changed owner source'
        req={**req,'request_id':str(uuid.uuid4()),'operation':'remove_state'}
        with self.assertRaises(Forbidden):self.broker.execute(req,role='orchestrator')
        self.assertEqual(len(self.world.writes),1)

    def _approved_fixture(self,question=False):
        import subprocess
        import test_worker as journeys
        from support import GitHub
        from factory_runner.contracts import attempt_uuid
        from factory_runner.questions import metadata
        from factory_runner.verification import Policy
        raw=subprocess.check_output([shutil.which('node'),'-e',"const f=require('./factory/tests/task-fixture.cjs');console.log('DATA:'+JSON.stringify({issue:f.issue,comment:f.comment,events:f.events,payload:f.input.payload}));"],timeout=10).decode()
        fixture=json.loads(raw.rsplit('DATA:',1)[1]);f=journeys.FactoryJourney();f.setUp();self.addCleanup(f.doCleanups)
        f.p=fixture['payload'];f.p.update(contract_version=2,base_sha=f.candidates.empty_base());f.id=attempt_uuid(f.p)
        config=f.policy.data;config['repository']=f.p['repository'];f.policy=Policy.from_mapping(config)
        f.github=GitHub(f.p);f.worker.github=f.github;f.worker.policy=f.policy
        if question:f.execution.agent_result={**f.execution.agent_result,'outcome':'question','question':{'text':'Which format?','context':'Approved format only.'}}
        f.ledger.reserve(f.id,f.p);f.ledger.accept(f.id,{'generation':1,'building':{'issue_number':23,'state':'Building','source_digest':f.p['source']['source_digest'],'marker_comment_id':77}})
        f.worker.dispatch(f.id);f.worker.run(f.id);a=f.ledger.get(f.id);self.assertEqual(a['result']['outcome'],'question' if question else 'done')
        self.ledger=f.ledger;self.world.issue={**fixture['issue'],'labels':[{'name':'Building'}]}
        self.world.comments=[fixture['comment'],{'id':77,'user':{'id':f.p['owner_author_id']},'body':'<!-- factory:attempt:v3 '+json.dumps(metadata(a),separators=(',',':'))+' -->\nExisting attempt', 'created_at':'2026-11-27T11:00:00Z','updated_at':'2026-11-27T11:00:00Z'}]
        self.world.events=fixture['events']+[{'id':43,'event':'unlabeled','label':{'name':'Approved'},'actor':{'id':f.p['owner_author_id']},'created_at':'2026-11-27T10:30:00Z'}]
        self.world.comment_time='2026-11-27T11:30:00Z'
        self.world.repository=f.p['repository'];self.world.pushed_sha=a['result']['pushed_sha']
        self.policy=BrokerPolicy(f.ledger,f.p['repository'],f.p['owner_author_id'],self.world,script=str(Path('factory/scripts/broker-policy.cjs').resolve()),node=shutil.which('node'))
        from factory_runner.github import ScopedGitHub
        from types import SimpleNamespace
        github=ScopedGitHub(SimpleNamespace(repository=f.p['repository'],owner_id=f.p['owner_author_id']),self.world)
        self.broker=Broker(f.ledger,f.p['repository'],f.p['owner_author_id'],self.world,authorize=self.policy,write_ready=lambda:True,github=github)
        return f

    def test_paused_completed_collection_publishes_then_releases_without_new_admission(self):
        from factory_runner.lifecycle import pause,collection_available
        from types import SimpleNamespace
        original=self._approved_fixture
        def paused_fixture(*args,**kwargs):
            f=original(*args,**kwargs);a=f.ledger.get(f.id);pause(f.ledger)
            services=SimpleNamespace(deadline=None,active=lambda id:False,
                observe=lambda id:{'all_stopped':True,'active':False,'proofs':a['result']['stopped_proofs']})
            self.broker.write_ready=lambda:False
            self.broker.collection_ready=lambda req:collection_available(f.ledger,services,req,lambda:True)
            return f
        self._approved_fixture=paused_fixture
        self.test_verified_publication_and_merged_tracking_use_exact_durable_receipts()
        self.assertIsNone(self.ledger.slot()['attempt_id'])
        with self.ledger.connect() as c:self.assertTrue(c.execute('SELECT paused FROM control WHERE id=1').fetchone()[0])

    def test_completed_collection_shape_never_opens_approval_or_refinement(self):
        self.broker.collection_ready=lambda request:True
        cases=[('post_comment',{'purpose':'attempt'}),('post_comment',{'purpose':'refinement'}),
            ('add_state',{'from_state':'Your QA','to_state':'Done'}),
            ('add_state',{'from_state':'Waiting for you','to_state':'Approved'}),('resume_answer',{})]
        for op,args in cases:
            self.assertFalse(self.broker.completed_collection_available({'operation':op,'arguments':args,'effect':{'attempt_id':'fixture'}}))
        self.assertFalse(self.broker.completed_collection_available({'operation':'post_comment','arguments':{'purpose':'result'},'effect':{'guard_execution_id':'refine:fixture'}}))

    def test_large_verification_publishes_without_duplicating_attempt_context(self):
        # Real tasks carry hundreds of named test outcomes. One complete attempt
        # fits the policy ceiling; a redundant tracking copy must not consume it.
        original=self._approved_fixture
        def large_fixture(*args,**kwargs):
            f=original(*args,**kwargs);a=f.ledger.get(f.id)
            ids=['synthetic-suite.'+str(i)+'.'+'named-test-'*8 for i in range(1400)]
            counts=a['result']['runner_checks']['suites'][0]['counts']
            counts.update(discovered=len(ids),executed=len(ids),passed=len(ids),failed=0,errored=0,skipped=0,test_ids=ids,skipped_test_ids=[])
            from factory_runner.contracts import canonical,MAX_BODY
            self.assertLess(len(canonical(a).encode()),MAX_BODY)
            self.assertGreater(len(canonical({'attempt':a,'tracked_attempt':a}).encode()),MAX_BODY)
            with f.ledger.tx() as c:
                c.execute('UPDATE attempts SET result=? WHERE id=?',(canonical(a['result']),f.id))
            return f
        self._approved_fixture=large_fixture
        self.test_verified_publication_and_merged_tracking_use_exact_durable_receipts()

    def test_verified_publication_and_merged_tracking_use_exact_durable_receipts(self):
        import subprocess
        f=self._approved_fixture();a=f.ledger.get(f.id)

        def plan():
            script="const fs=require('fs'),vm=require('vm');const names=['refinement-runtime','reservation-runtime','attempt-protocol','collection-runtime','question-runtime','tracking-runtime','publication-runtime'];const source=names.map(n=>fs.readFileSync('factory/scripts/'+n+'.cjs','utf8').split('module.exports =')[0]).join('\\n');const input=JSON.parse(fs.readFileSync(0,'utf8'));process.stdout.write(vm.runInNewContext(source+'\\nJSON.stringify(factoryCollectionPlan(s.issue,s.comments,s.pulls,a))',input,{timeout:1000}));"
            value={'s':{'issue':self.world.issue,'comments':self.world.comments,'pulls':self.world.pulls},'a':f.ledger.get(f.id)}
            return json.loads(subprocess.check_output([shutil.which('node'),'-e',script],input=json.dumps(value).encode(),timeout=3))
        def request(op,args,effect=None):
            return {'contract_version':2,'request_id':str(uuid.uuid4()),'repository':f.p['repository'],'operation':op,'arguments':args,
                'effect':effect or {'attempt_id':f.id,'generation':1,'source_digest':f.p['source']['source_digest']}}
        p=plan();f.ledger.effect(f.id,'pr',{'phase':'intent','content':p['pr_content'],'external':None})
        result=self.broker.execute(request('create_pr',{'issue_number':23,'sha':a['result']['pushed_sha'],**p['pr_content']}),role='orchestrator')
        self.assertEqual(result['state'],'confirmed')
        f.ledger.effect(f.id,'pr',{'phase':'confirmed','content':p['pr_content'],'external':{'number':3,'sha':a['result']['pushed_sha']}})
        body=plan()['result_body'];f.ledger.effect(f.id,'comment',{'phase':'intent','content':{'body':body},'external':None})
        result=self.broker.execute(request('post_comment',{'issue_number':23,'purpose':'result','body':body}),role='orchestrator')
        self.assertEqual(result['state'],'confirmed');f.ledger.effect(f.id,'comment',{'phase':'confirmed','content':{'body':body},'external':{'comment_id':result['data']['id']}})
        f.ledger.effect(f.id,'state',{'phase':'intent','content':{'state':'Your QA'},'external':None})
        for op in ('add_state','remove_state'):self.assertEqual(self.broker.execute(request(op,{'issue_number':23,'from_state':'Building','to_state':'Your QA'}),role='orchestrator')['state'],'confirmed')
        f.ledger.effect(f.id,'state',{'phase':'confirmed','content':{'state':'Your QA'},'external':{'issue_number':23,'state':'Your QA'}})
        f.ledger.release(f.id,{'generation':1,'stopped_proof':a['result']['stopped_proof'],'stopped_proofs':a['result']['stopped_proofs'],'publication':{'state':'Your QA','pr_number':3}})
        effect={'guard_execution_id':'track:merged-fixture','source_digest':f.p['source']['source_digest']}
        transition=lambda op:request(op,{'issue_number':23,'from_state':'Your QA','to_state':'Done'},effect)
        # A paused tracking exception still requires a genuine merge and exact head.
        with self.assertRaises(Forbidden):self.policy.authorize_terminal_tracking(transition('add_state'))
        self.world.pulls[0].update(merged=True,state='closed',merged_at='2026-11-27T13:00:00Z')
        original=self.world.pulls[0]['head']['sha'];self.world.pulls[0]['head']['sha']='f'*40
        with self.assertRaises(Forbidden):self.policy.authorize_terminal_tracking(transition('add_state'))
        self.world.pulls[0]['head']['sha']=original
        from factory_runner.api import create_app
        from support import ASGIClient
        self.broker.write_ready=lambda:False
        self.broker.terminal_ready=lambda:True
        client=ASGIClient(create_app(f.ledger,'b'*40,f.p['repository'],7,{'fixture'},ready=lambda:False,broker=self.broker))
        headers={'Authorization':'Bearer '+'b'*40}
        self.broker.terminal_ready=lambda:False
        self.assertEqual(client.request('POST','/v2/github/dispatch',json=transition('add_state'),headers=headers).status_code,503)
        self.broker.terminal_ready=lambda:True
        for op in ('add_state','remove_state'):
            self.assertEqual(client.request('POST','/v2/github/dispatch',json=transition(op),headers=headers).status_code,200)
        # The exception does not open refinement, publication or task admission.
        blocked=request('add_state',{'issue_number':23,'from_state':'Approved','to_state':'Building'},effect)
        self.assertEqual(client.request('POST','/v2/github/dispatch',json=blocked,headers=headers).status_code,503)
        self.assertEqual([x['name'] for x in self.world.issue['labels']],['Done'])

    def test_answer_derived_approval_requires_durable_claim_and_confirmed_first_step(self):
        from factory_runner.questions import question_body,answer_claim
        f=self._approved_fixture(question=True);a=f.ledger.get(f.id);body=question_body(a)
        def request(op,args):return {'contract_version':2,'request_id':str(uuid.uuid4()),'repository':f.p['repository'],'operation':op,'arguments':args,
            'effect':{'attempt_id':f.id,'generation':1,'source_digest':f.p['source']['source_digest']}}
        f.ledger.effect(f.id,'comment',{'phase':'intent','content':{'body':body},'external':None})
        result=self.broker.execute(request('post_comment',{'issue_number':23,'purpose':'question','body':body}),role='orchestrator')
        self.assertEqual(result['state'],'confirmed');f.ledger.effect(f.id,'comment',{'phase':'confirmed','content':{'body':body},'external':{'comment_id':result['data']['id']}})
        # Regression: the question must really postdate the approved refinement.
        posted=next(c for c in self.world.comments if c['body']==body)
        self.assertGreater(posted['created_at'],self.world.comments[0]['created_at'])
        f.ledger.effect(f.id,'state',{'phase':'intent','content':{'state':'Waiting for you'},'external':None})
        for op in ('add_state','remove_state'):self.assertEqual(self.broker.execute(request(op,{'issue_number':23,'from_state':'Building','to_state':'Waiting for you'}),role='orchestrator')['state'],'confirmed')
        f.ledger.effect(f.id,'state',{'phase':'confirmed','content':{'state':'Waiting for you'},'external':{'issue_number':23,'state':'Waiting for you'}})
        f.ledger.release(f.id,{'generation':1,'stopped_proof':a['result']['stopped_proof'],'stopped_proofs':a['result']['stopped_proofs'],'publication':{'state':'Waiting for you'}})
        self.world.comments.append({'id':90,'user':{'id':f.p['owner_author_id']},'body':'answer '+f.id+'-q1: Use the approved format.\nscope: unchanged','created_at':'2026-11-27T12:00:00Z','updated_at':'2026-11-27T12:00:00Z'})
        a=f.ledger.get(f.id);claim=answer_claim(a,self.world.comments,f.p['owner_author_id']);f.ledger.claim_answer(f.id,claim)
        self.assertEqual(self.broker.execute(request('resume_answer',{'issue_number':23}),role='orchestrator')['state'],'confirmed')
        self.assertEqual(self.broker.execute(request('complete_answer',{'issue_number':23}),role='orchestrator')['state'],'confirmed')
        self.assertEqual([v['name'] for v in self.world.issue['labels']],['Approved'])
