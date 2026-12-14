"""Owner scheduling maintenance: current saved publication, drain and refusal."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from factory.setup.maintenance import Maintenance, ApiRejected
from factory.setup.n8n_binding import KINDS, NAMES


class Api:
    def __init__(self):
        self.values = {k: {'id': k, 'name': NAMES[k], 'active': True,
            'versionId': 'saved-' + k, 'activeVersionId': 'published-' + k,
            'nodes': [{'fixture': k}], 'connections': {}, 'settings': {}} for k in KINDS}
        self.calls = []
        self.fail = None
        self.lost = False
    def get(self, id): return copy.deepcopy(self.values[id])
    def publication(self, id, version):
        self.calls.append((id, version))
        if self.fail: raise self.fail
        self.values[id].update(active=bool(version), activeVersionId=version)
        if self.lost: raise ValueError('lost acknowledgement')


class Runtime:
    def __init__(self):
        self.paused = False
        self.attempt = None
        self.guard = False
        self.active = []
        self.actions = []
        self.pause_failure = False
        self.resume_failure = False
    def runner(self): return {'paused': self.paused, 'slot': {'attempt_id': self.attempt, 'hold_reason': None}}
    def idle(self, state):
        if state['slot']['attempt_id']: raise ValueError('owned task')
    def n8n(self): return {'guard': [{'key': 'global', 'busy': self.guard}], 'active': self.active}
    def pause_idle(self):
        self.actions.append('pause_idle')
        if self.pause_failure: raise ValueError('task raced with pause')
        self.paused = True
    def pause(self): self.paused = True
    def resume(self, apply):
        self.actions.append(('resume', apply))
        if self.resume_failure: raise ValueError('qualification failed')
        if apply: self.paused = False
    def health(self):
        if self.paused: raise ValueError('runner not ready')


class SchedulingMaintenance(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / 'maintenance.json'
        self.v = {'deployment_id': 'fixture', 'workflow_ids': {k: k for k in KINDS}}
        self.api = Api(); self.runtime = Runtime(); self.time = 0
        self.m = Maintenance(self.v, self.path, self.api, self.runtime,
            clock=lambda: self.time, sleep=self.sleep)
    def sleep(self, seconds): self.time += seconds
    def reload(self):
        return Maintenance(self.v, self.path, self.api, self.runtime,
            clock=lambda: self.time, sleep=self.sleep)

    def test_plans_never_publish_unpublish_pause_or_write_receipt(self):
        result = self.m.pause(False)
        self.assertEqual(len(result['published']), 4)
        self.assertEqual(self.api.calls, []); self.assertEqual(self.runtime.actions, [])
        self.assertFalse(self.path.exists())

    def test_pause_resume_publish_current_saved_versions_and_preserve_inactive_state(self):
        self.api.values['track'].update(active=False, activeVersionId=None)
        self.m.pause(True)
        self.assertTrue(self.runtime.paused)
        self.assertTrue(all(not w['active'] for w in self.api.values.values()))
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)
        calls = self.api.calls[:]
        self.m.pause(True); self.assertEqual(calls, self.api.calls)
        self.m.resume(False); self.assertTrue(self.runtime.paused)
        self.m.resume(True)
        self.assertFalse(self.runtime.paused)
        self.assertEqual(self.api.values['refine']['activeVersionId'], 'saved-refine')
        self.assertIsNone(self.api.values['track']['activeVersionId'])
        self.assertEqual(self.api.calls[-1], ('reserve', 'saved-reserve'))
        calls = self.api.calls[:]
        self.reload().resume(True); self.assertEqual(calls, self.api.calls)

    def test_second_cycle_archives_completed_receipt(self):
        self.m.pause(True); self.m.resume(True)
        self.reload().pause(True)
        self.assertEqual(len(list(self.path.parent.glob('maintenance-*.json'))), 1)

    def test_owned_task_refused_before_any_api_write(self):
        self.runtime.attempt = 'owned'
        with self.assertRaisesRegex(ValueError, 'owned task'): self.m.pause(True)
        self.assertEqual(self.api.calls, []); self.assertFalse(self.path.exists())

    def test_racing_task_leaves_collect_available_and_does_not_claim_maintenance(self):
        self.runtime.pause_failure = True
        with self.assertRaisesRegex(ValueError, 'raced'): self.m.pause(True)
        self.assertFalse(self.api.values['refine']['active'])
        self.assertTrue(self.api.values['collect']['active'])
        self.assertEqual(self.reload().state['phase'], 'entering')
        self.assertFalse(self.runtime.paused)
        self.runtime.pause_failure = False
        self.reload().pause(True)
        self.assertTrue(self.runtime.paused)

    def test_held_guard_is_never_cleared(self):
        self.runtime.guard = True
        with self.assertRaisesRegex(ValueError, 'guard is held'): self.m.pause(True)
        self.assertTrue(self.runtime.guard)
        self.assertNotIn('pause_idle', self.runtime.actions)

    def test_waits_for_refine_before_pausing_and_times_out_without_cancelling(self):
        self.runtime.active = [{'id': 'running', 'workflowId': 'refine'}]
        with self.assertRaisesRegex(ValueError, 'did not drain'): self.m.pause(True, timeout=2)
        self.assertEqual(self.runtime.active[0]['id'], 'running')
        self.assertNotIn('pause_idle', self.runtime.actions)

    def test_lost_ack_is_read_back_without_repeating_post(self):
        self.api.lost = True
        self.m.pause(True)
        self.assertEqual(len(self.api.calls), 4)
        self.reload().pause(True)
        self.assertEqual(len(self.api.calls), 4)
        self.m.resume(True)
        self.assertEqual(len(self.api.calls), 8)

    def test_unknown_post_is_not_blindly_retried(self):
        self.api.fail = ValueError('unknown transport outcome')
        with self.assertRaises(ValueError): self.m.pause(True)
        self.api.fail = None
        with self.assertRaisesRegex(ValueError, 'Unresolved'): self.reload().pause(True)
        self.assertEqual(len(self.api.calls), 1)

    def test_auth_refusal_can_retry_after_key_fix(self):
        self.api.fail = ApiRejected('HTTP 403')
        with self.assertRaises(ApiRejected): self.m.pause(True)
        self.api.fail = None
        self.reload().pause(True)
        self.assertTrue(self.runtime.paused)

    def test_saved_edit_is_previewed_and_published_without_receipt_retirement(self):
        self.m.pause(True)
        self.api.values['refine'].update(versionId='edited',nodes=[{'reviewed':'new'}])
        before=self.path.read_bytes()
        plan=self.m.resume(False)
        self.assertEqual(plan['publish_saved_versions']['refine'],'edited')
        self.assertEqual(self.path.read_bytes(),before);self.assertTrue(self.runtime.paused)
        self.m.resume(True)
        self.assertEqual(self.api.values['refine']['activeVersionId'],'edited')
        self.assertNotIn('original',self.reload().state)
        with self.assertRaisesRegex(ValueError,'different deployment'):
            Maintenance({**self.v,'deployment_id':'other'},self.path,self.api,self.runtime)

    def test_concurrent_publication_of_originally_inactive_workflow_is_not_claimed_restored(self):
        self.api.values['track'].update(active=False, activeVersionId=None)
        self.m.pause(True)
        original = self.runtime.resume
        def changed(apply):
            original(apply)
            if apply: self.api.values['track'].update(active=True, activeVersionId='external-version')
        self.runtime.resume = changed
        with self.assertRaisesRegex(ValueError, 'resume failed'): self.m.resume(True)
        self.assertTrue(self.runtime.paused)
        self.assertEqual(self.reload().state['phase'], 'restore_failed')

    def test_failed_qualification_does_not_restore_scheduling(self):
        self.m.pause(True); self.runtime.resume_failure = True
        with self.assertRaisesRegex(ValueError, 'qualification failed'): self.m.resume(True)
        self.assertTrue(self.runtime.paused)
        self.assertTrue(all(not x['active'] for x in self.api.values.values()))

    def test_failed_publish_pauses_and_cleans_up_schedules(self):
        self.m.pause(True)
        original = self.api.publication
        def fail(id, version):
            if id == 'track' and version: raise ApiRejected('HTTP 403')
            original(id, version)
        self.api.publication = fail
        with self.assertRaisesRegex(ValueError, 'resume failed'): self.m.resume(True)
        self.assertTrue(self.runtime.paused)
        self.assertTrue(all(not x['active'] for x in self.api.values.values()))
        self.assertEqual(self.reload().state['phase'], 'restore_failed')
        self.api.publication = original
        self.reload().resume(True)
        self.assertFalse(self.runtime.paused)


class AtomicRunnerPause(unittest.TestCase):
    def test_idle_check_and_pause_are_one_transaction_and_busy_rolls_back(self):
        import test_ownership as fixtures
        from factory_runner.ownership import accept_deployment
        from factory_runner.config import Config
        from factory.setup.maintenance import Runtime as RealRuntime
        from unittest.mock import patch
        fixture = fixtures.Ownership('test_acceptance_is_explicit_paused_and_bound_to_package_and_inodes')
        fixture.setUp(); self.addCleanup(fixture.doCleanups)
        ledger, config = fixture.ledger, fixture.config
        accept_deployment(ledger, config, fixture.proof, 'atomic pause fixture')
        with ledger.tx() as db: db.execute('UPDATE control SET paused=0')
        runtime = RealRuntime({'compose_env':'fixture','project':'fixture'})
        def execute(argv, **kwargs):
            with patch.object(Config, 'load', return_value=config): exec(argv[-1], {})
        runtime.run = execute
        with ledger.tx() as db: db.execute("UPDATE reservation SET hold_reason='occupied'")
        with self.assertRaises(Exception): runtime.pause_idle()
        with ledger.connect() as db:
            self.assertEqual(db.execute('SELECT paused FROM control').fetchone()[0], 0)
        with ledger.tx() as db: db.execute('UPDATE reservation SET hold_reason=NULL')
        runtime.pause_idle()
        with ledger.connect() as db:
            self.assertEqual(db.execute('SELECT paused FROM control').fetchone()[0], 1)


class ApiBoundary(unittest.TestCase):
    def test_loopback_no_proxy_no_redirect_and_auth_refusal(self):
        import http.server
        import threading
        from unittest.mock import patch
        from factory.setup.maintenance import Api as RealApi
        calls = []
        class Handler(http.server.BaseHTTPRequestHandler):
            mode = 'ok'
            def log_message(self, *args): pass
            def do_GET(self):
                calls.append((self.path, self.headers.get('X-N8N-API-KEY')))
                if self.mode == 'redirect':
                    self.send_response(302); self.send_header('Location', '/secret-leak'); self.end_headers(); return
                if self.mode == 'denied':
                    self.send_response(403); self.end_headers(); return
                self.send_response(200); self.end_headers(); self.wfile.write(b'{"ok":true}')
        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
        self.addCleanup(server.server_close); self.addCleanup(server.shutdown)
        with tempfile.TemporaryDirectory() as folder:
            key = Path(folder) / 'key'; key.write_text('fixture-key'); key.chmod(0o600)
            api = RealApi(key, 'http://127.0.0.1:' + str(server.server_port))
            with patch.dict('os.environ', {'HTTP_PROXY':'http://127.0.0.1:1'}):
                self.assertEqual(api.get('fixture'), {'ok':True})
            self.assertEqual(calls, [('/api/v1/workflows/fixture', 'fixture-key')])
            Handler.mode = 'redirect'
            with self.assertRaisesRegex(ValueError, 'redirect refused'): api.get('fixture')
            self.assertEqual(len(calls), 2)
            Handler.mode = 'denied'
            with self.assertRaises(ApiRejected): api.get('fixture')
            with self.assertRaises(ValueError): RealApi(key, 'http://example.invalid')
            key.chmod(0o644)
            with self.assertRaises(ValueError): RealApi(key)


class OwnerCommandRouting(unittest.TestCase):
    def invoke(self, *args):
        import runpy
        from unittest.mock import patch
        from types import SimpleNamespace
        script = Path(__file__).resolve().parents[2] / 'scripts/manage.py'
        with patch('sys.argv', [str(script), *args]), patch('subprocess.run', return_value=SimpleNamespace(returncode=0)) as run:
            with self.assertRaises(SystemExit) as result: runpy.run_path(str(script), run_name='__main__')
            self.assertEqual(result.exception.code, 0)
        return run.call_args.args[0]

    def test_regular_pause_applies_scheduling_maintenance_and_plan_is_readonly(self):
        command = self.invoke('pause')
        self.assertEqual(Path(command[1]).name, 'maintenance-operational.py')
        self.assertEqual(command[2:], ['pause', '--apply'])
        self.assertEqual(self.invoke('pause', '--plan')[2:], ['pause'])
        self.assertEqual(self.invoke('pause', '--apply').count('--apply'), 1)

    def test_resume_uses_same_restore_path_and_legacy_alias_remains_compatible(self):
        self.assertEqual(self.invoke('resume')[2:], ['resume'])
        self.assertEqual(self.invoke('resume', '--apply')[2:], ['resume', '--apply'])
        self.assertEqual(self.invoke('maintenance', 'pause', '--apply')[2:], ['pause', '--apply'])

    def test_owner_task_recovery_routes_explicit_kind_to_shared_launcher(self):
        args = self.invoke('recover-task', 'not-started', '--attempt', 'fixture')
        self.assertEqual(Path(args[1]).name, 'recover-task.py')
        self.assertEqual(args[2:], ['not-started', '--attempt', 'fixture'])

    def test_owner_inspect_uses_host_diagnostics_with_optional_json(self):
        args = self.invoke('inspect', '--json')
        self.assertEqual(Path(args[1]).name, 'inspect-operational.py')
        self.assertEqual(args[2:], ['--json'])

    def test_internal_resume_cannot_reenter_regular_dispatcher(self):
        from factory.setup.maintenance import Runtime as RealRuntime
        from unittest.mock import Mock
        runtime = RealRuntime({'compose_env':'fixture','project':'fixture'}, owner_record='explicit fixture owner')
        runtime.run = Mock(return_value='{"owner_resumed":true}')
        self.assertEqual(runtime.resume(True), {'owner_resumed': True})
        args = runtime.run.call_args.args[0]
        self.assertEqual(Path(args[1]).name, 'resume-operational.py')
        self.assertNotIn('manage.py', ' '.join(args))
        self.assertEqual(args[-2:], ['--owner-record', 'explicit fixture owner'])

    def test_initial_resume_without_receipt_needs_no_api_key_and_never_publishes(self):
        from contextlib import redirect_stdout
        import io
        from unittest.mock import patch, Mock
        from factory.setup import maintenance as module
        with tempfile.TemporaryDirectory() as folder:
            metadata = Path(folder) / 'current.json'
            metadata.write_text(json.dumps({'root':folder,'repository':'MBroholm/software-factory','project':'software-factory'})); metadata.chmod(0o600)
            runtime = Mock(); runtime.resume.return_value = {'owner_resumed':True,'workflow_activation_performed':False}
            output = io.StringIO()
            with patch('sys.argv', ['maintenance', 'resume', '--apply']), patch.object(module, 'metadata_path', return_value=metadata), patch.object(module, 'Runtime', return_value=runtime), patch.object(module, 'Api', side_effect=AssertionError('initial resume must not access API')):
                with redirect_stdout(output): module.main()
            runtime.resume.assert_called_once_with(True)
            self.assertFalse(json.loads(output.getvalue())['workflow_activation_performed'])
            self.assertFalse((Path(folder) / 'maintenance.json').exists())

class CurrentSavedPublication(unittest.TestCase):
    setUp=SchedulingMaintenance.setUp
    reload=SchedulingMaintenance.reload
    sleep=SchedulingMaintenance.sleep
    def test_legacy_paused_receipt_accepts_new_saved_version_with_same_safety_rules(self):
        original={k:copy.deepcopy(w) for k,w in self.api.values.items()}
        self.m.pause(True)
        state=self.m.state;state.pop('published');state['original']=original;self.m.persist()
        self.api.values['refine']['versionId']='reviewed-import'
        self.reload().resume(True)
        self.assertEqual(self.api.values['refine']['activeVersionId'],'reviewed-import')

    def test_unknown_publish_is_not_replaced_by_a_new_draft_on_retry(self):
        self.m.pause(True)
        self.api.fail=ValueError('unknown transport outcome')
        with self.assertRaisesRegex(ValueError,'resume failed'):self.m.resume(True)
        before=self.api.calls[:];self.api.fail=None;self.api.values['refine']['versionId']='newer'
        with self.assertRaisesRegex(ValueError,'Uncertain publication'):self.reload().resume(True)
        self.assertEqual(self.api.calls,before)

    def test_completed_cycle_ignores_saved_edits_but_detects_changed_publication(self):
        self.m.pause(True);self.m.resume(True)
        self.api.values['refine']['versionId']='new-draft'
        before=self.api.calls[:];self.reload().resume(True);self.assertEqual(self.api.calls,before)
        self.api.values['refine'].update(activeVersionId='external',active=True)
        with self.assertRaisesRegex(ValueError,'publication state changed'):self.reload().resume(True)

    def test_inflight_legacy_restore_keeps_exact_targets_after_saved_edit(self):
        original={k:copy.deepcopy(w) for k,w in self.api.values.items()}
        self.m.pause(True)
        state=self.m.state;state.pop('published');state.update(original=original,phase='restoring',generation=1)
        state['actions']['resume1:refine']={'version':'published-refine','state':'intent','rejections':[]}
        self.m.persist();self.runtime.paused=False
        self.api.values['refine'].update(active=True,activeVersionId='published-refine',versionId='new-draft')
        before=self.api.calls[:];self.reload().resume(True)
        self.assertEqual(self.api.values['refine']['activeVersionId'],'published-refine')
        self.assertNotIn(('refine','published-refine'),self.api.calls[len(before):])

    def test_apply_selects_current_saved_versions_after_runner_validation(self):
        self.m.pause(True);self.m.resume(False)
        original=self.runtime.resume
        def changed(apply):
            original(apply)
            if apply:self.api.values['refine']['versionId']='latest-reviewed'
        self.runtime.resume=changed;self.m.resume(True)
        self.assertEqual(self.api.values['refine']['activeVersionId'],'latest-reviewed')
