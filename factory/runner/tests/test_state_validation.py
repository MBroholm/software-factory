"""Retained-state safety remains available without backup/restore features."""
import contextlib
import io
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from support import payload
from factory_runner.contracts import attempt_uuid
from factory_runner.ledger import Conflict,Ledger
from factory_runner.state_validation import validate_database


class RetainedState(unittest.TestCase):
    def test_read_only_validation_preserves_current_history(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'ledger.db';ledger=Ledger(path)
            ledger.append_evidence('lifecycle','fixture',{'retained':True})
            before=path.read_bytes();validate_database(path)
            self.assertEqual(path.read_bytes(),before)
            self.assertEqual(ledger.evidence_history('lifecycle','fixture')[0]['body'],{'retained':True})

    def test_incompatible_state_is_refused_without_rewriting(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'ledger.db';ledger=Ledger(path);p=payload()
            ledger.reserve(attempt_uuid(p),p)
            with ledger.connect() as c:c.execute("UPDATE attempts SET payload=json_set(payload,'$.contract_version',99)")
            before=path.read_bytes()
            with self.assertRaisesRegex(Conflict,'current-format Docker attempts'):validate_database(path)
            self.assertEqual(path.read_bytes(),before)
            with sqlite3.connect(path) as c:c.execute('PRAGMA user_version=999')
            before=path.read_bytes()
            with self.assertRaisesRegex(Conflict,'unsupported retained runner schema'):validate_database(path)
            self.assertEqual(path.read_bytes(),before)

    def test_removed_commands_are_rejected_before_config_or_state_access(self):
        from factory_runner.__main__ import main
        for mode in ([],['--factory']):
            for command in ('backup','restore'):
                with self.subTest(mode=mode,command=command),patch('sys.argv',['factory-runner',*mode,command,'--config','/nonexistent']),contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit) as result:
                    main()
                self.assertEqual(result.exception.code,2)
