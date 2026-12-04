"""Explicit host-tool compatibility checks; not container regression tests."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


class QuotaHostTools(unittest.TestCase):
    def test_installed_losetup_json_with_unassociated_file(self):
        binary = shutil.which('losetup')
        self.assertIsNotNone(binary, 'Host quota setup requires losetup')
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / 'unassociated.img'
            path.touch()
            result = subprocess.check_output(
                [binary, '--list', '--json', '--output', 'NAME', '--associated', str(path)],
                stderr=subprocess.PIPE, timeout=5)
            self.assertEqual(json.loads(result)['loopdevices'], [])


if __name__ == '__main__':
    unittest.main()
