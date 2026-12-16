"""Container process lifecycle without services, credentials or Docker jobs."""
from pathlib import Path
import tempfile
import threading
from types import SimpleNamespace
import unittest
from support import Clock,payload
from factory_runner.ledger import Ledger,Conflict
from factory_runner.services import Dispatch
from factory_runner.lifecycle import pause,inspect,shutdown


class ContainerLifecycle(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.ledger=Ledger(Path(tmp.name)/'ledger',Clock())

    def test_pause_is_durable(self):
        pause(self.ledger)
        reopened=Ledger(self.ledger.path)
        self.assertTrue(inspect(reopened)['paused'])

    def test_shutdown_cancels_before_stop_and_preserves_unknown_ownership(self):
        from factory_runner.contracts import attempt_uuid
        p=payload();p['contract_version']=2;id=attempt_uuid(p)
        self.ledger.reserve(id,p);events=[]
        class Services:
            deadline=None
            def stop(inner,attempt,reason):
                self.assertTrue(inspect(self.ledger)['paused'])
                self.assertIsNotNone(self.ledger.get(id)['cancellation'])
                events.append((attempt,reason));raise TimeoutError()
        runner=SimpleNamespace(ledger=self.ledger,services=Services(),
            reconciler=SimpleNamespace(reconcile=lambda id:None),
            dispatch=SimpleNamespace(close=lambda timeout:False))
        result=shutdown(runner,budget=.1)
        self.assertEqual(events,[(id,'cancellation')])
        self.assertEqual(result['slot']['attempt_id'],id)
        self.assertIn('unresolved',result['slot']['hold_reason'])

    def _finished_runner(self,outcome='done'):
        import test_worker as journeys
        from factory_runner.services import DockerServices
        from factory_runner.reconciler import Reconciler
        f=journeys.FactoryJourney();f.setUp();self.addCleanup(f.doCleanups)
        if outcome=='question':
            f.execution.agent_result={**f.execution.agent_result,'outcome':'question','question':{'text':'Which format?','context':'Approved format only.'}}
        elif outcome=='stuck':f.execution.empty=True
        elif outcome=='not-dispatched':f.github.valid=False
        a=f.run_attempt();self.assertEqual(a['result']['outcome'],'stuck' if outcome=='not-dispatched' else outcome)
        from contextlib import nullcontext
        proofs={p['execution']['job_id']:p for p in a['result']['stopped_proofs']}
        client=SimpleNamespace(bounded=lambda deadline:nullcontext(),
            status=lambda ref,deadline:{'execution':ref,'state':'stopped','stopped_proof':proofs[ref['job_id']]})
        services=DockerServices(f.ledger,client)
        runner=SimpleNamespace(ledger=f.ledger,services=services,reconciler=Reconciler(f.ledger,services),dispatch=SimpleNamespace(close=lambda timeout:True))
        return f,a,runner

    def test_completed_results_keep_identity_and_reopen_collectable_after_shutdown(self):
        for outcome in ('done','question','stuck','not-dispatched'):
            with self.subTest(outcome=outcome):
                f,a,runner=self._finished_runner(outcome)
                result=shutdown(runner)
                self.assertTrue(result['paused'])
                self.assertIsNone(result['attempt']['cancellation'])
                self.assertEqual(result['attempt']['result'],a['result'])
                self.assertEqual(result['attempt']['payload'],a['payload'])
                self.assertEqual(result['attempt']['effects'],a['effects'])
                self.assertEqual(result['slot']['attempt_id'],f.id)
                self.assertIsNone(result['slot']['hold_reason'])
                reopened=Ledger(f.ledger.path)
                self.assertIsNone(reopened.get(f.id)['cancellation'])
                self.assertEqual(reopened.get(f.id)['result'],a['result'])
                self.assertEqual(f.push.calls,[a['result']['pushed_sha']] if outcome=='done' else [])

    def test_completed_owner_cancellation_is_preserved(self):
        f,a,runner=self._finished_runner()
        cancelled={'reason':'Owner closed issue','closure_reference':'issue:1:closed'}
        f.ledger.cancel(f.id,cancelled)
        result=shutdown(runner)
        self.assertEqual(result['attempt']['cancellation'],cancelled)
        self.assertEqual(result['attempt']['result'],a['result'])

    def test_completed_unknown_changed_or_incomplete_proofs_hold_without_cancellation(self):
        for problem in ('unknown','changed','incomplete','controller'):
            with self.subTest(problem=problem):
                f,a,runner=self._finished_runner()
                if problem=='unknown':
                    def observe(id):raise TimeoutError('No fresh observation')
                    runner.services.observe=observe
                elif problem=='changed':
                    import copy
                    proofs=copy.deepcopy(a['result']['stopped_proofs']);proofs[0]['inspection']['sha256']='f'*64
                    runner.services.observe=lambda id:{'all_stopped':True,'active':False,'proofs':proofs}
                elif problem=='incomplete':
                    import json
                    bad={**a['result'],'stopped_proofs':a['result']['stopped_proofs'][:1]}
                    with f.ledger.tx() as c:c.execute('UPDATE attempts SET result=? WHERE id=?',(json.dumps(bad),f.id))
                else:runner.dispatch.close=lambda timeout:False
                result=shutdown(runner)
                self.assertEqual(result['slot']['attempt_id'],f.id)
                self.assertIn('unresolved',result['slot']['hold_reason'])
                self.assertIsNone(result['attempt']['cancellation'])
                self.assertIsNone(runner.services.deadline)

    def test_paused_collection_requires_readiness_exact_owner_and_fresh_stop_proofs(self):
        from factory_runner.lifecycle import collection_available
        f,a,runner=self._finished_runner();pause(f.ledger)
        request={'effect':{'attempt_id':f.id,'generation':1}}
        self.assertTrue(collection_available(f.ledger,runner.services,request,lambda:True))
        self.assertFalse(collection_available(f.ledger,runner.services,request,lambda:False))
        self.assertFalse(collection_available(f.ledger,runner.services,{'effect':{'attempt_id':f.id,'generation':2}},lambda:True))
        runner.services.is_active=lambda id:True
        self.assertFalse(collection_available(f.ledger,runner.services,request,lambda:True))
        runner.services.is_active=lambda id:False
        observe=runner.services.observe
        runner.services.observe=lambda id:{'all_stopped':False,'active':True,'proofs':[]}
        self.assertFalse(collection_available(f.ledger,runner.services,request,lambda:True))
        self.assertIsNone(runner.services.deadline)
        runner.services.observe=observe
        f.ledger.hold(f.id,'Uncertain publication')
        self.assertFalse(collection_available(f.ledger,runner.services,request,lambda:True))

    def test_runner_collection_wiring_requires_current_deployment_lease(self):
        from factory_runner.worker import Runner
        f,a,runner=self._finished_runner();pause(f.ledger)
        controller=SimpleNamespace(ledger=f.ledger,client=runner.services.client,
            dispatch=SimpleNamespace(active=lambda id:False),
            deployment_ownership=SimpleNamespace(valid=lambda:True))
        request={'effect':{'attempt_id':f.id,'generation':1}}
        self.assertTrue(Runner._collection_available(controller,request,lambda:True))
        controller.deployment_ownership=SimpleNamespace(valid=lambda:False)
        self.assertFalse(Runner._collection_available(controller,request,lambda:True))

    def test_paused_collection_refuses_owner_cancellation_and_unfinished_task(self):
        from factory_runner.lifecycle import collection_available
        f,a,runner=self._finished_runner();pause(f.ledger)
        request={'effect':{'attempt_id':f.id,'generation':1}}
        f.ledger.cancel(f.id,{'reason':'closed','closure_reference':'issue:1:closed'})
        self.assertFalse(collection_available(f.ledger,runner.services,request,lambda:True))
        from factory_runner.contracts import attempt_uuid
        p=payload();p['contract_version']=2;id=attempt_uuid(p);self.ledger.reserve(id,p);pause(self.ledger)
        self.assertFalse(collection_available(self.ledger,runner.services,{'effect':{'attempt_id':id,'generation':1}},lambda:True))

    def test_dispatch_shutdown_is_bounded_and_fences_new_work(self):
        entered=threading.Event();release=threading.Event()
        worker=SimpleNamespace(dispatch=lambda id:None,run=lambda id:(entered.set(),release.wait(2)))
        dispatch=Dispatch(worker);self.addCleanup(release.set)
        dispatch.dispatch('one');self.assertTrue(entered.wait(1))
        self.assertFalse(dispatch.close(timeout=.01))
        with self.assertRaises(Conflict):dispatch.dispatch('two')
        release.set();self.assertTrue(dispatch.close(timeout=1))

    def test_readiness_loss_keeps_recovery_reads_and_refuses_new_reservations(self):
        from support import ASGIClient
        from factory_runner.api import create_app
        from factory_runner.contracts import attempt_uuid
        ready={'value':True};submitted=[]
        app=create_app(self.ledger,'x'*32,'test/fixture',7,{'test'},submitted.append,lambda:ready['value'])
        client=ASGIClient(app);headers={'Authorization':'Bearer '+'x'*32}
        p=payload();p['contract_version']=2;id=attempt_uuid(p)
        self.assertEqual(client.request('PUT','/v2/attempts/'+id+'/reservation',json=p,headers=headers).status_code,201)
        ready['value']=False
        self.assertEqual(client.request('GET','/v2/health',headers=headers).status_code,503)
        self.assertEqual(client.request('GET','/v2/attempts/'+id,headers=headers).status_code,200)
        self.assertEqual(client.request('GET','/v2/slot',headers=headers).status_code,200)
        next_payload=payload(2);next_payload['contract_version']=2
        response=client.request('PUT','/v2/attempts/'+attempt_uuid(next_payload)+'/reservation',json=next_payload,headers=headers)
        self.assertEqual(response.status_code,503)
        self.assertEqual(submitted,[])
        self.assertEqual(self.ledger.slot()['attempt_id'],id)

    def test_health_validation_runs_off_the_http_event_loop(self):
        from support import ASGIClient
        from factory_runner.api import create_app
        event_thread = threading.get_ident(); checked = []
        def ready():
            checked.append(threading.get_ident())
            return True
        app = create_app(self.ledger, 'x'*32, 'test/fixture', 7, {'test'}, ready=ready)
        result = ASGIClient(app).request('GET', '/v2/health', headers={'Authorization': 'Bearer '+'x'*32})
        self.assertEqual(result.status_code, 200)
        self.assertTrue(checked)
        self.assertTrue(all(id != event_thread for id in checked))

    def test_clean_shutdown_order_is_pause_cancel_stop_reconcile_then_dispatch_drain(self):
        from factory_runner.contracts import attempt_uuid
        p=payload();p['contract_version']=2;id=attempt_uuid(p);self.ledger.reserve(id,p)
        events=[]
        def stop(attempt,reason):
            self.assertTrue(inspect(self.ledger)['paused'])
            self.assertIsNotNone(self.ledger.get(id)['cancellation']);events.append('stop')
        runner=SimpleNamespace(ledger=self.ledger,services=SimpleNamespace(stop=stop,deadline=None),
            reconciler=SimpleNamespace(reconcile=lambda attempt:events.append('reconcile')),
            dispatch=SimpleNamespace(close=lambda timeout:(events.append('drain') or True)))
        shutdown(runner)
        self.assertEqual(events,['stop','reconcile','drain'])
        self.assertEqual(self.ledger.slot()['attempt_id'],id) # Mocked stop never fabricates a release.
