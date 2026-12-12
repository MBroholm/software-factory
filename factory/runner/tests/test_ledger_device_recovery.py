"""Read-only planning and stopped, exact-history device-only ledger recovery."""
from contextlib import contextmanager
import json
from pathlib import Path
import shutil
import sqlite3
import unittest
from unittest.mock import patch

import test_ownership as fixtures
from factory.setup import ledger_recovery as recovery
from factory_runner.ledger import Conflict
from factory_runner.ownership import DeploymentOwnership, accepted_deployment
from factory_runner.state_fence import StateFence


class LedgerDeviceRecovery(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.Ownership('test_acceptance_is_explicit_paused_and_bound_to_package_and_inodes')
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.ledger = self.fixture.ledger
        self.config = self.fixture.config
        Path(self.ledger.path).chmod(0o600)
        from factory_runner.ownership import accept_deployment
        accept_deployment(self.ledger, self.config, self.fixture.proof, 'initial acceptance')

    @contextmanager
    def remounted(self):
        # Simulate the prior boot's receipt, leaving today's real stat/lease
        # operations intact. Lifecycle receipts are excluded from history_hash.
        fence = StateFence(self.ledger, self.config)
        old = fence._read()
        old['ledger_identity']['device'] -= 1
        accepted = self.ledger.evidence_history('lifecycle', self.config.deployment_id)[-1]['body']
        accepted['ledger_identity']['device'] -= 1
        accepted['lock_identity']['device'] -= 1
        with self.ledger.connect() as db:
            db.execute("INSERT INTO advanced_events(kind,identity,body,recorded_at) VALUES('lifecycle',?,?,1)",
                       (self.config.deployment_id, json.dumps(accepted)))
            db.commit()
        fence._write(old)
        yield

    def contents(self):
        return {p.name: p.read_bytes() for p in self.fixture.root.iterdir() if p.is_file()}

    def apply(self, plan):
        return recovery.recover_ledger(self.config, plan['snapshot_sha256'], 'owner test recovery')

    def test_cli_plans_and_applies_using_protected_config_without_starting_runner(self):
        import os
        import subprocess
        import sys
        from factory_runner.config import Config
        from factory_runner.ownership import accept_deployment
        from factory.setup.bootstrap import toml
        old = self.config
        data = {k: getattr(old, k) for k in (
            'deployment_id', 'repository', 'owner_id', 'target_kind',
            'target_identity', 'runner_image', 'policy_hash', 'workflow_hashes',
            'coding_model', 'execution_config')}
        data.update(version=1, ownership_file=str(old.ownership_file),
                    paths={k: str(self.fixture.root / k) for k in (
                        'ledger', 'work', 'checkout', 'candidates', 'verification', 'bundles', 'policy')},
                    credentials={k: str(self.fixture.root / k) for k in (
                        'orchestrator_bearer', 'github_orchestrator', 'github_git')})
        self.config = Config.from_mapping(data)
        accept_deployment(self.ledger, self.config, self.fixture.proof, 'CLI fixture acceptance')
        path = self.fixture.root / 'runner.toml'
        path.write_text(toml(data)); path.chmod(0o600)
        root = Path(__file__).resolve().parents[3]
        env = {**os.environ, 'PYTHONPATH': str(root) + ':' + str(root / 'factory/runner')}
        argv = [sys.executable, '-m', 'factory.setup.ledger_recovery',
                '--config', str(path), '--deployment-id', self.config.deployment_id]
        with self.remounted():
            before = self.contents()
            plan = json.loads(subprocess.check_output(argv, env=env, text=True))
            self.assertEqual(self.contents(), before)
            result = json.loads(subprocess.check_output(argv + [
                '--apply', '--expected-snapshot', plan['snapshot_sha256'],
                '--owner-record', 'explicit CLI recovery'], env=env, text=True))
            self.assertTrue(result['device_reaccepted']); self.assertTrue(result['paused'])
            self.assertFalse(json.loads(subprocess.check_output(argv, env=env, text=True))['device_reacceptance_required'])

    def test_device_only_plan_is_readonly_apply_audited_and_repeat_is_noop(self):
        with self.remounted():
            before = self.contents()
            plan = recovery.inspect_ledger(self.config)
            self.assertTrue(plan['device_reacceptance_required'])
            self.assertEqual(self.contents(), before)
            result = self.apply(plan)
            self.assertTrue(result['device_reaccepted'])
            audit = json.loads(Path(result['audit']).read_bytes())
            self.assertEqual(audit['before'], plan)
            self.assertEqual(Path(result['audit']).stat().st_mode & 0o777, 0o600)
            self.assertTrue(accepted_deployment(self.ledger, self.config))
            self.assertEqual(StateFence(self.ledger, self.config)._hash(), plan['snapshot']['history_hash'])
            repeated = recovery.inspect_ledger(self.config)
            self.assertFalse(repeated['device_reacceptance_required'])
            self.assertEqual(self.apply(repeated), {
                'device_reaccepted': False, 'audit': None, 'paused': True, 'history_unchanged': True})

    def test_unchanged_identity_plan_and_apply_do_not_add_acceptance_or_audit(self):
        before = self.contents()
        plan = recovery.inspect_ledger(self.config)
        self.assertFalse(plan['device_reacceptance_required'])
        self.apply(plan)
        self.assertEqual(self.contents(), before)

    def test_plan_reports_unpaused_empty_state_and_apply_pauses_without_changing_history(self):
        with self.ledger.tx() as db:
            db.execute('UPDATE control SET paused=0')
        with self.remounted():
            plan = recovery.inspect_ledger(self.config)
            self.assertFalse(plan['paused'])
            self.assertTrue(self.apply(plan)['paused'])
            self.assertEqual(StateFence(self.ledger, self.config)._hash(), plan['snapshot']['history_hash'])

    def test_exact_copied_database_is_refused_even_when_history_matches(self):
        path = Path(self.ledger.path)
        retained = self.fixture.root / 'retained'
        path.rename(retained)
        shutil.copyfile(retained, path)
        path.chmod(0o600)
        with self.assertRaisesRegex(Conflict, 'inode changed'):
            recovery.inspect_ledger(self.config)

    def test_rewound_history_missing_fence_and_changed_package_refused_without_writes(self):
        fence_path = Path(str(self.config.ownership_file) + '.history.json')
        original = fence_path.read_bytes()
        for bad in ('rewound', 'pending', 'missing', 'package'):
            with self.subTest(bad=bad):
                value = json.loads(original)
                if bad == 'rewound': value['history_hash'] = '0' * 64
                if bad == 'pending': value['pending'] = {'history_hash': value['history_hash']}
                if bad == 'missing': fence_path.unlink()
                else: fence_path.write_text(json.dumps(value))
                old_image = self.config.runner_image
                if bad == 'package': self.config.runner_image = 'runner@sha256:' + 'e' * 64
                before = self.contents()
                with self.assertRaises(Conflict): recovery.inspect_ledger(self.config)
                self.assertEqual(self.contents(), before)
                self.config.runner_image = old_image
                fence_path.write_bytes(original)

    def test_replaced_ownership_file_with_same_contents_is_refused(self):
        path = self.config.ownership_file
        old = path.with_suffix('.retained')
        path.rename(old)
        path.write_bytes(old.read_bytes()); path.chmod(0o600)
        with self.assertRaisesRegex(Conflict, 'Ownership record changed'):
            recovery.inspect_ledger(self.config)

    def test_held_slot_and_uncertain_effects_block_before_audit_or_pause(self):
        for field in ('slot', 'broker'):
            with self.subTest(field=field):
                with self.ledger.connect() as db:
                    if field == 'slot': db.execute("UPDATE reservation SET hold_reason='uncertain'")
                    else:
                        db.execute("INSERT INTO advanced_events(kind,identity,body,recorded_at) VALUES('broker_effect','write',?,1)", (json.dumps({'request_id': 'unknown'}),))
                    db.commit()
                before = self.contents()
                with self.assertRaises(Conflict): recovery.inspect_ledger(self.config)
                self.assertEqual(self.contents(), before)
                if field == 'slot':
                    with self.ledger.connect() as db:
                        db.execute('UPDATE reservation SET hold_reason=NULL'); db.commit()

    def test_active_deployment_lease_and_changed_plan_block_apply(self):
        with self.remounted():
            plan = recovery.inspect_ledger(self.config)
            before = self.contents()
            with DeploymentOwnership(self.config):
                with self.assertRaises(Conflict): self.apply(plan)
            with self.assertRaisesRegex(Conflict, 'plan changed'):
                recovery.recover_ledger(self.config, '0' * 64, 'owner test recovery')
            self.assertEqual(self.contents(), before)

    def test_acceptance_rejects_a_closed_or_foreign_supplied_lease(self):
        import copy
        from factory_runner.ownership import accept_deployment
        with DeploymentOwnership(self.config) as lease:
            with self.assertRaisesRegex(Conflict, 'held deployment lease'):
                accept_deployment(self.ledger, copy.deepcopy(self.config), self.fixture.proof,
                                  'cannot use foreign lease', ownership=lease)
        with self.assertRaisesRegex(Conflict, 'held deployment lease'):
            accept_deployment(self.ledger, self.config, self.fixture.proof,
                              'cannot use closed lease', ownership=lease)

    def test_audit_failure_never_changes_fence_or_acceptance(self):
        with self.remounted():
            plan = recovery.inspect_ledger(self.config)
            before = self.contents()
            with patch('factory.setup.recovery.save', side_effect=OSError('audit storage failed')):
                with self.assertRaises(OSError): self.apply(plan)
            self.assertEqual(self.contents(), before)

    def test_changed_history_after_audit_is_refused_and_audit_retained(self):
        from factory.setup.recovery import save
        def changed(path, value):
            save(path, value)
            with self.ledger.connect() as db:
                db.execute("INSERT INTO advanced_events(kind,identity,body,recorded_at) VALUES('artifact','changed','{}',1)")
                db.commit()
        with self.remounted():
            plan = recovery.inspect_ledger(self.config)
            fence = StateFence(self.ledger, self.config)._read()
            with patch('factory.setup.recovery.save', side_effect=changed):
                with self.assertRaises(Conflict): self.apply(plan)
            self.assertEqual(StateFence(self.ledger, self.config)._read(), fence)
            self.assertEqual(len(list(self.fixture.root.glob('.device-reaccept-*'))), 1)

    def test_interrupted_acceptance_keeps_audit_and_refuses_unexplained_partial_state(self):
        def interrupted(ledger, config, *args, **kwargs):
            StateFence(ledger, config).transfer()
            raise OSError('acceptance interrupted after transfer')
        with self.remounted():
            plan = recovery.inspect_ledger(self.config)
            with patch.object(recovery, 'accept_deployment', side_effect=interrupted):
                with self.assertRaises(OSError): self.apply(plan)
            self.assertEqual(len(list(self.fixture.root.glob('.device-reaccept-*'))), 1)
            self.assertEqual(StateFence(self.ledger, self.config)._read()['history_hash'], plan['snapshot']['history_hash'])
            with self.assertRaisesRegex(Conflict, 'Exact accepted package'):
                recovery.inspect_ledger(self.config)
