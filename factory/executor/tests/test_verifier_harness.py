"""Reviewed synthetic source only; never execute submitted task code on host."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class VerifierHarness(unittest.TestCase):
    def test_isolated_python_discovers_child_tests_importing_source_root(self):
        harness=Path(__file__).resolve().parents[2]/'verification/harness.py'
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/'tests').mkdir()
            (root/'synthetic_source.py').write_text('VALUE = 42\n')
            (root/'tests/test_synthetic.py').write_text(
                'import unittest\nfrom synthetic_source import VALUE\n'
                'class Synthetic(unittest.TestCase):\n'
                ' def test_value(self): self.assertEqual(VALUE, 42)\n')
            report=root/'result.json'
            result=subprocess.run([sys.executable,'-I','-B',str(harness),
                '--start-directory','tests','--report',str(report)],cwd=root,
                capture_output=True,timeout=5)
            self.assertEqual(result.returncode,0,result.stderr.decode())
            self.assertEqual(json.loads(report.read_text())['events'],[
                {'id':'test_synthetic.Synthetic.test_value','outcome':'passed'}])
            self.assertFalse(list(root.rglob('__pycache__')))
