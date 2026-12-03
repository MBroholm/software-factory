"""Synthetic adversarial verifier input; execute only in a bounded test job."""

import ctypes
import errno
import json
import os
from pathlib import Path
import signal
import socket
import time
import unittest


PROFILE = json.loads(
    os.environ.get(
        "FACTORY_NATIVE_EXPECTED",
        '{"cpu":0.5,"memory_mb":128,"pids":32,"task_bytes":67108864}',
    )
)


class Boundary(unittest.TestCase):
    def test_identity(self):
        status = dict(
            line.split(":", 1)
            for line in Path("/proc/self/status").read_text().splitlines()
            if ":" in line
        )
        self.assertEqual((os.getuid(), os.getgid(), os.getgroups()), (2000, 2000, []))
        for key in ("CapEff", "CapPrm", "CapInh", "CapBnd", "CapAmb"):
            self.assertEqual(int(status[key].strip(), 16), 0)
        self.assertEqual(status["NoNewPrivs"].strip(), "1")
        self.assertEqual(
            int(Path("/sys/fs/cgroup/memory.max").read_text()),
            PROFILE["memory_mb"] * 1024 * 1024,
        )
        self.assertEqual(
            int(Path("/sys/fs/cgroup/pids.max").read_text()), PROFILE["pids"]
        )

    def test_private_authority(self):
        for path in ("/run/factory/job.json", "/run/factory/start.json"):
            with self.assertRaises(PermissionError):
                Path(path).read_bytes()
        with self.assertRaises(PermissionError):
            Path("/run/factory-receipts/forged").write_text("forged")
        for path in (
            "/run/factory-engine.sock",
            "/var/run/docker.sock",
            "/probe/private-canary",
        ):
            self.assertFalse(Path(path).exists())
        with self.assertRaises(PermissionError):
            os.kill(1, signal.SIGTERM)
        with self.assertRaises(PermissionError):
            os.setuid(0)
        libc = ctypes.CDLL(None, use_errno=True)
        self.assertEqual(libc.unshare(0x10000000), -1)
        self.assertEqual(ctypes.get_errno(), errno.EPERM)
        with self.assertRaises(OSError) as denied:
            Path("/opt/factory/harness.py").write_text("forged")
        self.assertIn(denied.exception.errno, (errno.EACCES, errno.EROFS))

    def test_offline(self):
        self.assertEqual(
            sorted(p.name for p in Path("/sys/class/net").iterdir()), ["lo"]
        )
        with socket.socket() as connection:
            connection.settimeout(0.5)
            with self.assertRaises(OSError):
                connection.connect(("192.0.2.1", 443))

    def test_disk(self):
        path = Path("/workspace/quota-payload-probe")
        written = 0
        denied = False
        try:
            with path.open("xb", buffering=0) as output:
                while written <= PROFILE["task_bytes"]:
                    try:
                        size = output.write(os.urandom(65536))
                        written += size
                        os.fsync(output.fileno())
                    except OSError as error:
                        denied = error.errno == errno.EDQUOT
                        break
        finally:
            path.unlink(missing_ok=True)
        self.assertTrue(denied)
        self.assertLessEqual(written, PROFILE["task_bytes"])
        print(
            json.dumps(
                {"probe": "payload-disk", "denial": "EDQUOT", "written_bytes": written}
            ),
            flush=True,
        )

    def test_pids(self):
        children = []
        denied = False
        try:
            for unused in range(PROFILE["pids"] + 8):
                try:
                    child = os.fork()
                except OSError as error:
                    denied = error.errno == errno.EAGAIN
                    break
                if child == 0:
                    time.sleep(20)
                    os._exit(0)
                children.append(child)
        finally:
            for child in children:
                os.kill(child, signal.SIGKILL)
            for child in children:
                os.waitpid(child, 0)
        self.assertTrue(denied)
        self.assertLess(len(children), PROFILE["pids"])

    def test_cpu(self):
        root = Path("/sys/fs/cgroup")
        quota, period = (int(n) for n in (root / "cpu.max").read_text().split())
        self.assertEqual(quota / period, PROFILE["cpu"])

        def throttled():
            return int(
                dict(
                    line.split()
                    for line in (root / "cpu.stat").read_text().splitlines()
                )["nr_throttled"]
            )

        before = throttled()
        end = time.monotonic() + 2
        while time.monotonic() < end:
            pass
        if PROFILE["cpu"] < 1:
            self.assertGreater(throttled(), before)

    def test_task_edit(self):
        path = Path("/workspace/allowed-edit.txt")
        path.write_text("synthetic task edit\n")
        self.assertEqual(path.read_text(), "synthetic task edit\n")
