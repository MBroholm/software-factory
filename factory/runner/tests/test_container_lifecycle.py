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
