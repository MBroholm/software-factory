"""Typed broker contract with fake GitHub only; no credentials or network."""
import copy
from pathlib import Path
import tempfile
import unittest
import uuid
from support import Clock
from factory_runner.ledger import Ledger, Conflict
from factory_runner.contracts import digest
from factory_runner.github_broker import Broker, Forbidden


class Remote:
    def __init__(self):
        self.calls=[];self.status=200;self.fail=False;self.data=[]
        self.owner=7;self.source='a'*64
    def request(self,method,path,body=None):
        self.calls.append((method,path,body))
        if self.fail:raise TimeoutError('synthetic secret must never appear in envelope')
        return self.status,copy.deepcopy(self.data)
    def authorize(self,request):
        if self.owner!=7 or request['effect']['source_digest']!=self.source:raise Forbidden('source changed')
        return True


class BrokerContracts(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.ledger=Ledger(Path(self.tmp.name)/'ledger',Clock());self.remote=Remote()
        self.broker=Broker(self.ledger,'test/fixture',7,self.remote,authorize=self.remote.authorize,write_ready=lambda:True)
    def request(self,operation='list_comments',arguments=None,effect=None):
        return {'contract_version':2,'request_id':str(uuid.uuid4()),'operation':operation,'repository':'test/fixture',
                'arguments':arguments if arguments is not None else {'issue_number':1,'page':1,'per_page':2},'effect':effect}
    def write(self):
        return self.request('post_comment',{'issue_number':1,'purpose':'refinement','body':'fixture refinement'},
            {'guard_execution_id':'fixture-guard-1','source_digest':self.remote.source})

    def test_closed_operations_roles_targets_and_opaque_urls_cannot_proxy(self):
        for operation in ('merge','graphql','request','push','delete_comment','edit_pr'):
            with self.subTest(operation=operation),self.assertRaises(Forbidden):self.broker.execute(self.request(operation),role='orchestrator')
        for role in ('agent','executor','gateway','owner','git-transport'):
            with self.subTest(role=role),self.assertRaises(Forbidden):self.broker.execute(self.request(),role=role)
        bad=self.request();bad['repository']='other/repo'
        with self.assertRaises(Forbidden):self.broker.execute(bad,role='orchestrator')
        bad=self.request();bad['url']='https://evil.example'
        with self.assertRaises(ValueError):self.broker.execute(bad,role='orchestrator')
        self.assertEqual(self.remote.calls,[])

    def test_pagination_is_bounded_explicit_and_has_no_arbitrary_next_url(self):
        self.remote.data=[{'id':1,'body':'one','token':'never return this'},{'id':2,'body':'two'}]
        request=self.request();result=self.broker.execute(request,role='orchestrator')
        self.assertEqual(self.remote.calls[0],('GET','issues/1/comments?per_page=2&page=1',None))
        self.assertEqual(result['pagination'],{'page':1,'per_page':2,'next_page':2,'complete':False})
        self.assertNotIn('token',str(result));self.assertNotIn('headers',result)
        self.assertEqual(self.broker.execute(request,role='orchestrator'),result);self.assertEqual(len(self.remote.calls),1)
        self.remote.data=[];request=self.request(arguments={'issue_number':1,'page':2,'per_page':2})
        self.assertTrue(self.broker.execute(request,role='orchestrator')['pagination']['complete'])
        for page,per_page in ((0,100),(101,100),(1,0),(1,101),(True,10)):
            with self.assertRaises(ValueError):self.broker.execute(self.request(arguments={'issue_number':1,'page':page,'per_page':per_page}),role='orchestrator')

    def test_write_intent_precedes_dispatch_and_duplicates_or_changed_content_do_not_repeat(self):
        request=self.write();self.remote.status=201;self.remote.data={'id':10,'body':'fixture refinement','user':{'id':7}}
        original=self.remote.request
        def inspect(method,path,body):
            history=self.ledger.evidence_history('broker_request',request['request_id'])
            self.assertEqual(history[-1]['body']['state'],'intent')
            return original(method,path,body)
        self.remote.request=inspect
        result=self.broker.execute(request,role='orchestrator');self.assertEqual(result['state'],'confirmed')
        self.assertEqual(self.broker.execute(request,role='orchestrator'),result)
        changed=copy.deepcopy(request);changed['arguments']['body']='changed'
        with self.assertRaises(Conflict):self.broker.execute(changed,role='orchestrator')
        changed['request_id']=str(uuid.uuid4())
        with self.assertRaises(Conflict):self.broker.execute(changed,role='orchestrator')
        self.assertEqual(len(self.remote.calls),1)

    def test_lost_ack_and_server_errors_remain_unknown_across_restart(self):
        for failure in ('timeout','500'):
            self.setUp();request=self.write()
            if failure=='timeout':self.remote.fail=True
            else:self.remote.status=500;self.remote.data={'message':'synthetic secret'}
            result=self.broker.execute(request,role='orchestrator')
            self.assertEqual(result['state'],'unknown');self.assertNotIn('synthetic secret',str(result))
            reopened=Broker(self.ledger,'test/fixture',7,self.remote,authorize=self.remote.authorize,write_ready=lambda:True)
            self.assertEqual(reopened.execute(request,role='orchestrator'),result);self.assertEqual(len(self.remote.calls),1)

    def test_owner_source_and_write_readiness_are_checked_before_dispatch(self):
        for field,value in (('owner',8),('source','b'*64)):
            self.setUp();setattr(self.remote,field,value)
            request=self.write();request['effect']['source_digest']='a'*64
            with self.assertRaises(Forbidden):self.broker.execute(request,role='orchestrator')
            self.assertEqual(self.remote.calls,[])
        blocked=Broker(self.ledger,'test/fixture',7,self.remote)
        with self.assertRaises(Forbidden):blocked.execute(self.write(),role='orchestrator')
        self.assertEqual(self.remote.calls,[])

    def test_initial_approved_and_arbitrary_labels_cannot_be_granted(self):
        for label in ('Approved','Flagged','arbitrary'):
            with self.subTest(label=label),self.assertRaises(Forbidden):
                self.broker.execute(self.request('add_state',{'issue_number':1,'from_state':'Waiting for you','to_state':label},
                    {'guard_execution_id':'fixture','source_digest':'a'*64}),role='orchestrator')
        with self.assertRaises(Forbidden):self.broker.execute(self.request('resume_answer',{'issue_number':1},
            {'guard_execution_id':'fixture','source_digest':'a'*64}),role='orchestrator')

    def test_read_paths_ref_limits_and_duplicate_item_ids(self):
        for ref in ('other','main?url=evil','refs/heads/main','../main','https://evil.example'):
            with self.assertRaises(ValueError):self.broker.execute(self.request('get_ref',{'ref':ref}),role='orchestrator')
        self.remote.data=[{'id':1},{'id':1}]
        receipt=self.broker.execute(self.request(),role='orchestrator')
        self.assertEqual(receipt['state'],'unknown');self.assertEqual(receipt['failure_code'],'invalid_response');self.assertIsNone(receipt['data'])

    def test_only_durable_unchanged_owner_answer_can_resume_and_edits_are_rechecked(self):
        from test_worker import FactoryJourney
        from factory_runner.questions import question_body,answer_claim
        from support import outcome
        case=FactoryJourney();case.setUp();self.addCleanup(case.doCleanups)
        case.execution.agent_result={**outcome(),'outcome':'question','question':{'text':'Which format?','context':'Approved format only.'}}
        a=case.run_attempt();body=question_body(a)
        for kind,content,external in [('comment',{'body':body},{'comment_id':80}),('state',{'state':'Waiting for you'},{'state':'Waiting for you','issue_number':1})]:
            case.ledger.effect(case.id,kind,{'phase':'intent','content':content,'external':None})
            case.ledger.effect(case.id,kind,{'phase':'confirmed','content':content,'external':external})
        case.ledger.release(case.id,{'generation':1,'stopped_proof':a['result']['stopped_proof'],
            'stopped_proofs':a['result']['stopped_proofs'],'publication':{'state':'Waiting for you'}})
        question={'id':80,'body':body,'user':{'id':7},'created_at':'2026-11-29T12:00:00Z','updated_at':'2026-11-29T12:00:00Z'}
        answer={'id':90,'body':f'answer {case.id}-q1: JSON.\nscope: unchanged','user':{'id':7},'created_at':'2026-11-29T13:00:00Z','updated_at':'2026-11-29T13:00:00Z'}
        claim=answer_claim(a,[question,answer],7);case.ledger.claim_answer(case.id,claim)
        class CurrentAnswer:
            def verify_answer(self,attempt,claim):
                if answer_claim(attempt,[question,answer],7)!=claim:raise ValueError('changed claim')
                return True
        self.remote.source=case.p['source']['source_digest'];self.remote.data=[{'name':'Approved'},{'name':'Waiting for you'}]
        broker=Broker(case.ledger,'test/fixture',7,self.remote,authorize=self.remote.authorize,write_ready=lambda:True,github=CurrentAnswer())
        request=self.request('resume_answer',{'issue_number':1},{'attempt_id':case.id,'generation':1,'source_digest':self.remote.source})
        self.assertEqual(broker.execute(request,role='orchestrator')['state'],'confirmed')
        self.assertEqual(self.remote.calls[-1][2],{'labels':['Approved']})
        # Independently recheck the live answer policy; dispatch replay itself
        # is already fenced by the immutable operation/effect registration.
        answer['body']=f'answer {case.id}-q1: More scope.\nscope: changed'
        with self.assertRaises(Forbidden):broker._authorize(request)
        self.assertEqual(len(self.remote.calls),1)

    def test_concurrent_requests_issue_one_external_write_and_keep_exact_intent(self):
        from concurrent.futures import ThreadPoolExecutor
        request=self.write();self.remote.status=201;self.remote.data={'id':10,'body':'fixture refinement','user':{'id':7}}
        with ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(lambda _:self.broker.execute(request,role='orchestrator'),range(2)))
        self.assertEqual(len(self.remote.calls),1)
        self.assertTrue(all(r['state'] in ('unknown','confirmed') for r in results))
        intent=self.ledger.evidence_history('broker_intent',request['request_id'])
        self.assertEqual(len(intent),1);self.assertEqual(intent[0]['body']['request'],request)

    def test_competing_poll_request_ids_cannot_duplicate_one_logical_effect(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        request=self.write();other=copy.deepcopy(request);other['request_id']=str(uuid.uuid4())
        self.remote.status=201;self.remote.data={'id':10,'body':'fixture refinement','user':{'id':7}}
        gate=Barrier(2)
        def dispatch(value):
            gate.wait(timeout=5)
            try:return self.broker.execute(value,role='orchestrator')['state']
            except Conflict:return 'conflict'
        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes=list(pool.map(dispatch,[request,other]))
        self.assertCountEqual(outcomes,['confirmed','conflict'])
        self.assertEqual(len(self.remote.calls),1)

    def test_malformed_write_receipt_is_explicit_unknown_and_never_replayed(self):
        request=self.write();self.remote.status=201;self.remote.data={'id':10,'body':'wrong','user':{'id':8}}
        result=self.broker.execute(request,role='orchestrator')
        self.assertEqual(result['state'],'unknown');self.assertIsNone(result['data'])
        self.assertEqual(self.broker.execute(request,role='orchestrator'),result)
        self.assertEqual(len(self.remote.calls),1)


    def test_historical_transition_effect_key_cannot_be_replayed_under_new_identity(self):
        from factory_runner.contracts import canonical
        request=self.request('add_state',{'issue_number':1,'from_state':'Ideas','to_state':'Refining'},
            {'guard_execution_id':'fixture-guard','source_digest':'a'*64})
        old=digest({'repository':'test/fixture','operation':'add_state','effect':request['effect'],'issue_number':1,'purpose':None})
        with self.ledger.tx() as c:
            c.execute("INSERT INTO advanced_events(kind,identity,body,recorded_at) VALUES('broker_effect',?,?,?)",(old,canonical({'request_id':str(uuid.uuid4())}),self.ledger.clock()))
        with self.assertRaises(Conflict):self.broker.execute(request,role='orchestrator')
        self.assertEqual(self.remote.calls,[])

    def test_own_durable_write_intent_does_not_deadlock_readiness_or_hide_other_unknowns(self):
        from factory_runner.ownership import unresolved_broker
        def ready():
            with self.ledger.connect() as c:return not unresolved_broker(c,excluding=self.ledger.broker_readiness_context.get())
        self.broker.write_ready=ready
        request=self.write();self.remote.status=201
        self.remote.data={'id':91,'body':request['arguments']['body'],'user':{'id':7}}
        self.assertEqual(self.broker.execute(request,role='orchestrator')['state'],'confirmed')
        self.assertIsNone(self.ledger.broker_readiness_context.get())
        unknown=self.write();unknown['effect']['guard_execution_id']='fixture-guard-2';self.remote.fail=True
        self.assertEqual(self.broker.execute(unknown,role='orchestrator')['state'],'unknown')
        before=len(self.remote.calls)
        blocked=self.write();blocked['effect']['guard_execution_id']='fixture-guard-3'
        with self.assertRaises(Forbidden):self.broker.execute(blocked,role='orchestrator')
        self.assertEqual(len(self.remote.calls),before)
        self.assertEqual(self.broker.receipt(unknown['request_id'],role='orchestrator')['state'],'unknown')

    def test_repository_events_keep_only_the_issue_identity_for_queue_ordering(self):
        self.remote.data=[{'id':91,'event':'labeled','label':{'name':'Approved'},
            'created_at':'2026-12-02T08:00:00Z','issue':{'number':6,'body':'not needed for queue ordering','token':'never return'}}]
        result=self.broker.execute(self.request('list_repository_events',{'page':1,'per_page':100}),role='orchestrator')
        self.assertEqual(result['data'][0]['issue'],{'number':6})
        self.assertNotIn('never return',str(result));self.assertNotIn('not needed for queue ordering',str(result))


    def test_idle_read_polling_never_writes_ledger_and_cache_is_bounded(self):
        from unittest.mock import patch
        with patch.object(self.ledger, 'tx', side_effect=AssertionError('read must not transact')):
            with patch('factory_runner.github_broker.READ_CACHE_ENTRIES', 3):
                requests = [self.request() for _ in range(5)]
                for request in requests:
                    self.broker.execute(request, role='orchestrator')
                self.assertEqual(len(self.broker._reads), 3)
                self.assertLessEqual(self.broker._read_bytes, 8 * 1024 * 1024)
                with self.assertRaises(Exception) as missing:
                    self.broker.receipt(requests[0]['request_id'], role='orchestrator')
                from factory_runner.ledger import Missing
                self.assertIsInstance(missing.exception, Missing)
        with self.ledger.connect() as c:
            self.assertEqual(c.execute('SELECT count(*) FROM advanced_events').fetchone()[0], 0)

    def test_read_receipts_expire_and_restart_can_observe_fresh_data(self):
        from unittest.mock import patch
        from factory_runner.ledger import Missing
        request = self.request()
        with patch('factory_runner.github_broker.time.monotonic', return_value=100):
            first = self.broker.execute(request, role='orchestrator')
            self.assertEqual(self.broker.receipt(request['request_id'], role='orchestrator'), first)
        with patch('factory_runner.github_broker.time.monotonic', return_value=401):
            with self.assertRaises(Missing): self.broker.receipt(request['request_id'], role='orchestrator')
            self.remote.data = [{'id': 12, 'body': 'fresh'}]
            self.assertNotEqual(self.broker.execute(request, role='orchestrator')['data'], first['data'])
        reopened = Broker(self.ledger, 'test/fixture', 7, self.remote)
        with self.assertRaises(Missing): reopened.receipt(request['request_id'], role='orchestrator')
        self.assertEqual(reopened.execute(request, role='orchestrator')['data'], self.remote.data)

    def test_read_size_bound_and_return_values_cannot_mutate_cached_observation(self):
        from unittest.mock import patch
        self.remote.data = [{'id': 12, 'body': 'x' * 1000}]
        with patch('factory_runner.github_broker.READ_CACHE_BYTES', 2500):
            for _ in range(5): self.broker.execute(self.request(), role='orchestrator')
            self.assertLessEqual(self.broker._read_bytes, 2500)
        request = self.request()
        result = self.broker.execute(request, role='orchestrator')
        result['data'][0]['body'] = 'tampered'
        self.assertEqual(self.broker.receipt(request['request_id'], role='orchestrator')['data'][0]['body'], 'x' * 1000)
        changed = copy.deepcopy(request); changed['arguments']['issue_number'] = 2
        with self.assertRaises(Conflict): self.broker.execute(changed, role='orchestrator')
        write = self.write(); write['request_id'] = request['request_id']
        with self.assertRaises(Conflict): self.broker.execute(write, role='orchestrator')
        self.assertEqual(len(self.ledger.evidence_history('broker_request', request['request_id'])), 0)

    def test_write_reconciliation_ignores_reads_but_retains_missing_unknown_and_exclusion(self):
        from factory_runner.contracts import canonical
        from factory_runner.ownership import unresolved_broker
        id = str(uuid.uuid4())
        with self.ledger.tx() as c:
            # Unrelated read bodies need not even be decoded by write reconciliation.
            c.execute("INSERT INTO advanced_events(kind,identity,body,recorded_at) VALUES('broker_request',?,'not-json',0)", (str(uuid.uuid4()),))
            c.execute("INSERT INTO advanced_events(kind,identity,body,recorded_at) VALUES('broker_effect',?,?,0)", ('effect', canonical({'request_id': id})))
            self.assertTrue(unresolved_broker(c))
            self.assertTrue(unresolved_broker(c, excluding=id))
            for state, blocked, excluded in [('intent', True, False), ('unknown', True, True), ('confirmed', False, False), ('definitive_failure', False, False)]:
                c.execute("INSERT INTO advanced_events(kind,identity,body,recorded_at) VALUES('broker_request',?,?,0)", (id, canonical({'state': state})))
                self.assertEqual(unresolved_broker(c), blocked)
                self.assertEqual(unresolved_broker(c, excluding=id), excluded)


if __name__=='__main__':unittest.main()
