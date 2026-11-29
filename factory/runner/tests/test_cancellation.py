from test_recovery import Recovery
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from factory_runner.codex import Codex
from factory_runner.ledger import Conflict

class Cancellation(Recovery):
    def test_cancel_during_codex_preparation_prevents_process_creation(self):
        self.accept()
        self.w.dispatch(self.id)
        with TemporaryDirectory() as folder:
            root = Path(folder)
            self.w.codex = Codex(SimpleNamespace(
                work_root=root, codex_home=root / 'auth', model_id='test-model',
            ))
            mkdir = Path.mkdir
            attempt_dir = root / 'attempts' / self.id

            def cancel_during_preparation(path, *args, **kwargs):
                mkdir(path, *args, **kwargs)
                if path == attempt_dir:
                    self.l.cancel(self.id, {
                        'reason': 'issue closed', 'closure_reference': 'issue:1:closed',
                    })

            with (patch.object(Path, 'mkdir', cancel_during_preparation),
                  patch('factory_runner.codex.subprocess.Popen') as spawn):
                spawn.side_effect = RuntimeError('unexpected process creation')
                self.w.run(self.id)
                spawn.assert_not_called()

        attempt = self.l.get(self.id)
        self.assertTrue(attempt['result']['cancelled'])
        self.assertIn('cancelled before launch', attempt['result']['stuck_reason'])
        self.assertFalse(self.w.git.pushes)
        self.assertEqual(self.l.slot()['attempt_id'], self.id)

    def test_before_dispatch_suppresses_start(self):
        self.accept();self.l.cancel(self.id,{'reason':'issue closed','closure_reference':'issue:1:closed'})
        self.r.reconcile()
        with self.assertRaises(Conflict):self.w.dispatch(self.id)
        self.assertFalse(self.s.starts);self.assertTrue(self.l.get(self.id)['result']['stopped_proof'])
    def test_active_cancel_requires_empty_tree(self):
        self.accept();self.w.dispatch(self.id);self.l.claim_worker(self.id,self.s.stopped(self.id))
        self.l.cancel(self.id,{'reason':'issue closed','closure_reference':'issue:1:closed'})
        calls=[];self.s.stop=lambda id:calls.append(id);self.observation(False)
        self.r.reconcile();self.assertEqual(calls,[self.id]);self.assertIsNone(self.l.get(self.id)['result'])
        self.assertEqual(self.l.slot()['attempt_id'], self.id)
        self.observation(True);self.r.reconcile();self.assertTrue(self.l.get(self.id)['result']['cancelled'])
    def test_expired_worker_stops_without_new_deadline(self):
        self.accept();self.w.dispatch(self.id);self.l.claim_worker(self.id,self.s.stopped(self.id));self.observation(False)
        calls=[];self.s.stop=lambda id:calls.append(id);self.clock.advance(1800);self.r.reconcile()
        self.assertEqual(calls,[self.id]);self.assertIsNone(self.l.get(self.id)['result'])
    def test_cancellation_observed_after_agent_prevents_push(self):
        self.accept()
        original=self.w.codex.run
        def run(*args):
            result=original(*args)
            self.l.cancel(self.id,{'reason':'issue closed','closure_reference':'issue:1:closed'})
            return result
        self.w.codex.run=run;self.w.dispatch(self.id);self.w.run(self.id)
        self.assertEqual(len(self.w.codex.prompts), 1)
        self.assertFalse(self.w.git.pushes);self.assertTrue(self.l.get(self.id)['result']['cancelled'])

    def test_cancel_during_push_read_records_unissued_without_spawning(self):
        self.accept(); self.w.dispatch(self.id)
        original = self.w.git.push
        def read_then_push(*args, **kwargs):
            push = next(e for e in self.l.get(self.id)['effects'] if e['kind'] == 'push')
            self.assertEqual(push['status'], 'pending')
            self.l.cancel(self.id, {'reason':'issue closed','closure_reference':'issue:1:closed'})
            return original(*args, **kwargs)
        self.w.git.push = read_then_push
        self.w.run(self.id)
        attempt = self.l.get(self.id)
        self.assertFalse(self.w.git.pushes)
        self.assertTrue(attempt['result']['cancelled'])
        self.assertEqual(next(e for e in attempt['effects'] if e['kind'] == 'push')['external'],
                         {'outcome':'not_issued'})
        self.assertEqual(self.l.slot()['attempt_id'], self.id)
        release = {'generation':1,'stopped_proof':attempt['result']['stopped_proof'],
                   'publication':{'state':'Done'}}
        with self.assertRaisesRegex(Conflict, 'state unconfirmed'):
            self.l.release(self.id, release)
        done = {'state':'Done'}
        self.l.effect(self.id, 'closure_state', {'phase':'intent','content':done,'external':None})
        self.l.effect(self.id, 'closure_state', {'phase':'confirmed','content':done,
                                              'external':{**done,'issue_number':1}})
        self.l.release(self.id, release)
        self.assertIsNone(self.l.slot()['attempt_id'])

    def test_cancel_after_push_dispatch_preserves_uncertain_effect(self):
        self.accept(); self.w.dispatch(self.id)
        original = self.w.git.hit
        def interrupt_after_dispatch(boundary):
            if boundary == 'after_push':
                self.l.cancel(self.id, {'reason':'issue closed','closure_reference':'issue:1:closed'})
                raise RuntimeError('push acknowledgement lost')
            original(boundary)
        self.w.git.hit = interrupt_after_dispatch
        self.w.run(self.id)
        attempt = self.l.get(self.id)
        self.assertEqual(self.w.git.pushes, [self.id])
        self.assertTrue(attempt['result']['cancelled'])
        self.assertEqual(next(e for e in attempt['effects'] if e['kind'] == 'push')['status'], 'unknown')
        self.assertEqual(self.l.slot()['hold_reason'], 'unknown effect: push')
