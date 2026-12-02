"""Kernel process/session freshness with synthetic proc files; no service changes."""
import copy
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from factory.executor.daemon_identity import verify
from factory.executor.identity import digest
from factory.executor.registry import Held


class DaemonIdentity(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
        process=self.root/'123';process.mkdir();(process/'comm').write_text('dockerd\n')
        self.stat('99')
        body={'version':2,'daemon_id':'daemon','boot_id':'boot',
            'process':{'pid':123,'start_ticks':99,'comm':'dockerd'}}
        self.marker={**body,'daemon_session':digest(body)}
    def stat(self,ticks):
        (self.root/'123/stat').write_text('123 (dockerd) '+' '.join(['S']+['0']*18+[ticks]))
    def check(self):return verify(self.marker,'daemon','boot',proc_root=self.root)
    def test_exact_process_lifetime(self):self.assertEqual(self.check(),self.marker['daemon_session'])
    def test_pid_reuse_missing_process_or_wrong_command_refuses(self):
        self.stat('100')
        with self.assertRaises(Held):self.check()
        self.stat('99');(self.root/'123/comm').write_text('unrelated')
        with self.assertRaises(Held):self.check()
        (self.root/'123/stat').unlink()
        with self.assertRaises(OSError):self.check()
    def test_old_random_markers_tampering_and_boot_change_refuse(self):
        original=copy.deepcopy(self.marker)
        for key,value in (('version',True),('daemon_id','other'),('boot_id','other'),('daemon_session','0'*64)):
            self.marker={**original,key:value}
            with self.assertRaises(Held):self.check()
        self.marker={key:value for key,value in original.items() if key not in ('version','process')}
        with self.assertRaises(Held):self.check()
