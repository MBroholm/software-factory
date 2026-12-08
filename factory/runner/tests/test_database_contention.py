"""Concurrent receipt persistence waits, and failed writes never get replayed."""
from pathlib import Path
import sqlite3
import tempfile
import threading
import unittest
from unittest.mock import patch
from support import ASGIClient
from factory_runner.api import create_app
from factory_runner.ledger import Ledger, Busy
import test_github_broker as fixtures


class DatabaseContention(unittest.TestCase):
    setUp=fixtures.BrokerContracts.setUp
    request=fixtures.BrokerContracts.request
    write=fixtures.BrokerContracts.write
    def held_transport(self, release_after):
        def request(method, path, body=None):
            self.remote.calls.append((method,path,body))
            acquired=threading.Event()
            def hold():
                with self.ledger.connect() as c:
                    c.execute('BEGIN IMMEDIATE');acquired.set()
                    threading.Event().wait(release_after)
                    c.rollback()
            thread=threading.Thread(target=hold);thread.start()
            self.addCleanup(thread.join)
            self.assertTrue(acquired.wait(2))
            return 201,{'id':10,'body':'fixture refinement','user':{'id':7}}
        return request

    def test_receipt_persistence_waits_beyond_old_two_second_limit(self):
        request=self.write()
        self.remote.request=self.held_transport(2.3)
        result=self.broker.execute(request,role='orchestrator')
        self.assertEqual(result['state'],'confirmed')
        self.assertEqual(self.broker.receipt(request['request_id'],role='orchestrator')['state'],'confirmed')
        self.assertEqual(len(self.remote.calls),1)

    def test_exhausted_lock_budget_after_write_keeps_intent_and_never_redispatches(self):
        request=self.write();self.remote.request=self.held_transport(.2)
        with patch.object(self.ledger,'LOCK_WAIT_SECONDS',.02):
            with self.assertRaises(Busy):self.broker.execute(request,role='orchestrator')
        # Wait only for this known fixture owner, then reconcile the same identity.
        threading.Event().wait(.25)
        self.assertEqual(self.broker.receipt(request['request_id'],role='orchestrator')['state'],'unknown')
        self.assertEqual(self.broker.execute(request,role='orchestrator')['state'],'unknown')
        self.assertEqual(len(self.remote.calls),1)



class DatabaseBusyAPI(unittest.TestCase):
    def test_busy_is_json_503_and_unrelated_sql_errors_are_not_hidden(self):
        with tempfile.TemporaryDirectory() as temporary:
            ledger=Ledger(Path(temporary)/'ledger')
            broker=fixtures.Broker(ledger,'test/fixture',7,fixtures.Remote())
            client=ASGIClient(create_app(ledger,'x'*32,'test/fixture',7,{'a'*64},broker=broker))
            with patch.object(broker,'execute',side_effect=Busy('private detail')):
                r=client.request('POST','/v2/github/dispatch',json={},headers={'Authorization':'Bearer '+'x'*32})
            self.assertEqual(r.status_code,503)
            self.assertEqual(r.json(),{'error':'runner database busy','reconcile_required':True})
            with self.assertRaises(sqlite3.OperationalError):
                with ledger.tx() as c:c.execute('SELECT * FROM nonexistent_fixture_table')
