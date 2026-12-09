"""One-build reservation remains atomic without an n8n shared guard."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
import tempfile
import unittest
from support import payload, Clock
from factory_runner.contracts import attempt_uuid
from factory_runner.ledger import Ledger, Conflict


class AtomicSlot(unittest.TestCase):
    def test_competing_tasks_claim_exactly_one_durable_slot(self):
        with tempfile.TemporaryDirectory() as root:
            ledger=Ledger(Path(root)/'db',Clock());gate=Barrier(2)
            def reserve(number):
                task=payload(number);id=attempt_uuid(task);gate.wait(timeout=5)
                try:ledger.reserve(id,task);return id
                except Conflict:return None
            with ThreadPoolExecutor(max_workers=2) as pool:
                results=list(pool.map(reserve,[1,2]))
            winners=[value for value in results if value]
            self.assertEqual(len(winners),1)
            self.assertEqual(ledger.slot()['attempt_id'],winners[0])
            self.assertEqual(ledger.slot()['generation'],1)
            self.assertEqual(Ledger(Path(root)/'db',Clock()).slot()['attempt_id'],winners[0])
