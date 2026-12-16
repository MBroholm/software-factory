"""Offline controls for the explicitly authorized one-time recovery utility."""
import json,runpy,shutil,subprocess,unittest,uuid
from pathlib import Path
import test_broker_policy as broker_tests
from factory_runner.contracts import digest
from factory_runner.ledger import Conflict
from factory_runner.github_broker import Forbidden
helpers=runpy.run_path(str(Path(__file__).with_name('qa-result-20261216.py')))
recover=helpers['recover'];finish=helpers['finish_handoff']

class Recovery(unittest.TestCase):
    def setUp(self):
        self.fixture=broker_tests.LivePolicy('runTest');self.fixture.setUp();self.addCleanup(self.fixture.doCleanups)
        f=self.fixture._approved_fixture();self.f=f;self.policy=self.fixture.policy;self.broker=self.fixture.broker;self.world=self.fixture.world
        def plan():
            script="const fs=require('fs'),vm=require('vm');const names=['refinement-runtime','reservation-runtime','attempt-protocol','collection-runtime','question-runtime','tracking-runtime','publication-runtime'];const source=names.map(n=>fs.readFileSync('factory/scripts/'+n+'.cjs','utf8').split('module.exports =')[0]).join('\\n');const input=JSON.parse(fs.readFileSync(0,'utf8'));process.stdout.write(vm.runInNewContext(source+'\\nJSON.stringify(factoryCollectionPlan(s.issue,s.comments,s.pulls,a))',input,{timeout:1000}));"
            value={'s':{'issue':self.world.issue,'comments':self.world.comments,'pulls':self.world.pulls},'a':f.ledger.get(f.id)}
            return json.loads(subprocess.check_output([shutil.which('node'),'-e',script],input=json.dumps(value).encode()))
        a=f.ledger.get(f.id);p=plan();f.ledger.effect(f.id,'pr',{'phase':'intent','content':p['pr_content'],'external':None})
        def request(op,args):return {'contract_version':2,'request_id':str(uuid.uuid4()),'repository':f.p['repository'],'operation':op,'arguments':args,'effect':{'attempt_id':f.id,'generation':1,'source_digest':f.p['source']['source_digest']}}
        self.broker.execute(request('create_pr',{'issue_number':23,'sha':a['result']['pushed_sha'],**p['pr_content']}),role='orchestrator')
        f.ledger.effect(f.id,'pr',{'phase':'confirmed','content':p['pr_content'],'external':{'number':3,'sha':a['result']['pushed_sha']}})
        self.body=plan()['result_body'];f.ledger.effect(f.id,'comment',{'phase':'intent','content':{'body':self.body},'external':None})
        self.req=request('post_comment',{'issue_number':23,'purpose':'result','body':self.body})
        self.broker.authorize=lambda r:False
        with self.assertRaises(Forbidden):self.broker.execute(self.req,role='orchestrator')
        self.broker.authorize=self.policy;self.writes=len(self.world.writes)
    def call(self,apply=False,**kw):
        a=self.f.ledger.get(self.f.id)
        return recover(self.f.ledger,self.policy,self.broker,self.f.id,apply=apply,expected_head=kw.get('head',a['result']['pushed_sha']),expected_body_hash=kw.get('body_hash',digest({'body':self.body})))
    def test_preview_then_exact_once_preserves_history_and_slot(self):
        self.assertFalse(self.call()['applied']);self.assertEqual(len(self.world.writes),self.writes)
        self.assertTrue(self.call(True)['comment_confirmed']);self.assertEqual(len(self.world.writes),self.writes+1)
        self.assertEqual(self.f.ledger.slot()['attempt_id'],self.f.id)
        h=self.f.ledger.evidence_history('broker_request',self.req['request_id']);self.assertEqual([x['body']['state'] for x in h],['intent','definitive_failure','intent','confirmed'])
        with self.assertRaises(Conflict):self.call(True)
        self.assertEqual(len(self.world.writes),self.writes+1)
    def test_changed_head_or_content_refused_without_post(self):
        for kw in ({'head':'f'*40},{'body_hash':'f'*64}):
            with self.assertRaises(Conflict):self.call(True,**kw)
        self.assertEqual(len(self.world.writes),self.writes)
    def test_only_completed_service_shutdown_is_reconciled(self):
        self.f.ledger.cancel(self.f.id,{'closure_reference':'factory-service-shutdown','reason':'Container service stopping'})
        self.assertTrue(self.call()['service_shutdown_marker_to_reconcile'])
        self.assertTrue(self.call(True)['comment_confirmed'])
        self.assertIsNone(self.f.ledger.get(self.f.id)['cancellation'])
    def test_complete_handoff_keeps_same_pr_and_releases_only_after_QA(self):
        report=self.call(True)
        result=finish(self.f.ledger,self.policy,self.broker,self.f.id,self.f.ledger.get(self.f.id)['result']['pushed_sha'],report['comment_id'])
        self.assertTrue(result['slot_released']);self.assertEqual(result['state'],'Your QA')
        self.assertIsNone(self.f.ledger.slot()['attempt_id']);self.assertEqual(len(self.world.pulls),1)
        self.assertEqual(self.f.ledger.get(self.f.id)['status'],'released')
    def test_owner_cancellation_is_never_cleared(self):
        self.f.ledger.cancel(self.f.id,{'closure_reference':'issue:23:closed','reason':'Owner closed issue'})
        with self.assertRaises(Conflict):self.call(True)
        self.assertEqual(len(self.world.writes),self.writes)
    def test_existing_comment_refused(self):
        self.world.comments.append({'id':999,'body':self.body,'user':self.world.issue['user'],'created_at':'2026-01-02T00:00:00Z','updated_at':'2026-01-02T00:00:00Z'})
        with self.assertRaises(Conflict):self.call(True)
        self.assertEqual(len(self.world.writes),self.writes)
    def test_unknown_or_upstream_denial_never_replayed(self):
        last=self.f.ledger.evidence_history('broker_request',self.req['request_id'])[-1]['body']
        for change in ({'state':'unknown'},{'completed_at':123}):
            with self.f.ledger.tx() as c:self.broker._event(c,self.req['request_id'],{**last,**change})
            with self.assertRaises(Conflict):self.call(True)
        self.assertEqual(len(self.world.writes),self.writes)

if __name__=='__main__':unittest.main()
