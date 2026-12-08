"""Persistent settings survive repeats; mismatched stores never regenerate keys."""
import json
from pathlib import Path
import tempfile
import unittest
import uuid
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from factory.setup.bootstrap import retained_identity,regression_policy,write,pause_for_update
from factory.setup.initialization import owner_settings,env_text


class VolumeSetup(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
        self.binding={'deployment':str(uuid.uuid4()),'project':'factory-test-settings','daemon':'rootless-fixture'}

    def test_identity_keys_stay_stable_and_changed_binding_is_refused(self):
        first=retained_identity(self.root,**self.binding)
        second=retained_identity(self.root,**self.binding)
        self.assertEqual(first,second)
        self.assertEqual(len(first['orchestrator_bearer']),64)
        self.assertNotIn('executor_bearer',first)
        before=(self.root/'identity.json').read_bytes()
        for key in ('deployment','project','daemon'):
            with self.subTest(key=key),self.assertRaises(ValueError):
                retained_identity(self.root,**{**self.binding,key:'changed'})
            self.assertEqual((self.root/'identity.json').read_bytes(),before)

    def test_identical_settings_are_not_rewritten_and_input_is_private_literal(self):
        p=self.root/'owner.env';content='FACTORY_CONTROL_TABLE_ID=table123\n'
        write(p,content);inode=p.stat().st_ino;write(p,content)
        self.assertEqual(p.stat().st_ino,inode);self.assertEqual(owner_settings(p)['FACTORY_CONTROL_TABLE_ID'],'table123')
        for invalid in ('FACTORY_CONTROL_TABLE_ID=$HOME\n','FACTORY_MODE=advanced\n','FACTORY_CONTROL_TABLE_ID=a\nFACTORY_CONTROL_TABLE_ID=b\n'):
            write(p,invalid)
            with self.assertRaises(ValueError):owner_settings(p)
        p.chmod(0o644)
        with self.assertRaises(ValueError):owner_settings(p)

    def test_rebuild_refuses_owned_task_and_only_pauses_empty_slot(self):
        import sqlite3
        ledger=self.root/'ledger.sqlite3'
        with sqlite3.connect(ledger) as db:
            db.executescript("CREATE TABLE control(id INTEGER,paused INTEGER);INSERT INTO control VALUES(1,0);CREATE TABLE reservation(id INTEGER,attempt_id TEXT,hold_reason TEXT);INSERT INTO reservation VALUES(1,'owned',NULL);")
        with self.assertRaisesRegex(ValueError,'Task still owned/held'):pause_for_update(ledger)
        with sqlite3.connect(ledger) as db:
            self.assertEqual(db.execute('SELECT paused FROM control').fetchone()[0],0)
            self.assertEqual(db.execute('SELECT attempt_id FROM reservation').fetchone()[0],'owned')
            db.execute('UPDATE reservation SET attempt_id=NULL')
        pause_for_update(ledger)
        with sqlite3.connect(ledger) as db:self.assertEqual(db.execute('SELECT paused FROM control').fetchone()[0],1)

    def test_generic_policy_has_all_test_paths_and_no_product_contract(self):
        images={role:'factory-'+role+'@sha256:'+'a'*64 for role in ('agent','verifier')}
        policy=regression_policy(images,'test/fixture').data
        self.assertEqual(len(policy['suites']),1)
        suite=policy['suites'][0]
        self.assertIn('/opt/factory/regression.py',suite['argv'])
        self.assertEqual(suite['allowed_skipped_tests'],['product.no-tests-available'])
        for folder in ('product/tests/**','factory/tests/**','factory/runner/tests/**','factory/executor/tests/**','factory/gateway/tests/**'):
            self.assertIn(folder,policy['existing_test_paths'])

    def test_existing_javascript_test_edits_and_deletions_are_flagged(self):
        from factory_runner.verification import classify_changes
        images={role:'factory-'+role+'@sha256:'+'a'*64 for role in ('agent','verifier')}
        policy=regression_policy(images,'test/fixture').data
        for path in ('product/game.test.mjs','product/deep/score.test.js','product/score.test.cjs'):
            before=[{'path':path,'kind':'file','sha256':'a'*64}]
            after=[{'path':path,'kind':'file','sha256':'b'*64}]
            with self.subTest(path=path):
                self.assertEqual(classify_changes(policy,before,after)['flagged_paths'],[path])
                self.assertEqual(classify_changes(policy,before,[])['flagged_paths'],[path])
                self.assertEqual(classify_changes(policy,[],after)['flagged_paths'],[])


if __name__=='__main__':unittest.main()
