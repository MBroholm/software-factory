"""One regression entry point must run all groups and never hide absent/failing tests."""
import contextlib
import io
from pathlib import Path
import shutil
import tempfile
import sys
import unittest
from unittest.mock import patch
from factory.verification import regression
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from factory_runner.verification_adapters import parse_report
import json

ROOT=Path(__file__).resolve().parents[3]


class RegressionCommand(unittest.TestCase):
    def setUp(self):
        temporary=tempfile.TemporaryDirectory();self.addCleanup(temporary.cleanup);self.root=Path(temporary.name)
        self.harness=ROOT/'factory/verification/harness.py'
        self.test='import unittest\nclass Example(unittest.TestCase):\n def test_value(self):self.assertEqual(1,1)\n'
        for _,folder in regression.PYTHON_SUITES[:3]:
            path=self.root/folder;path.mkdir(parents=True)
            (path/'test_same_name.py').write_text(self.test)
        scripts=self.root/'factory/scripts';scripts.mkdir(parents=True)
        for kind in ('refine','reserve','collect','track'):(scripts/f'build-{kind}.cjs').write_text('process.exit(0);')
        checks=self.root/'factory/tests/integration';checks.mkdir(parents=True)
        (checks/'check-compose.py').write_text('print("synthetic offline config check")')

    def run_checks(self,**kwargs):
        with patch.object(regression,'NODE_CHECKS',()),contextlib.redirect_stdout(io.StringIO()):
            return regression.run_suite(self.root,harness=self.harness,**kwargs)

    def test_all_required_suites_run_without_product_and_report_is_parseable(self):
        report,groups=self.run_checks()
        self.assertTrue(all(g['passed'] for g in groups))
        counts=parse_report('unittest-json',json.dumps(report).encode())
        self.assertIn('product.no-tests-available',counts['skipped_test_ids'])
        for group in ('runner','executor','gateway'):
            self.assertTrue(any(e['id'].startswith(group+'.test_same_name') for e in report['events']))

    def test_product_failure_fails_but_remaining_groups_still_run(self):
        product=self.root/'product/tests';product.mkdir(parents=True)
        (product/'test_failure.py').write_text(self.test.replace('Equal(1,1)','Equal(1,2)'))
        report,groups=self.run_checks()
        self.assertFalse(next(g for g in groups if g['id']=='product')['passed'])
        self.assertTrue(any(e['id'].startswith('product.') and e['outcome']=='failed' for e in report['events']))
        self.assertTrue(next(g for g in groups if g['id']=='generator.track')['passed'])

    def test_missing_or_empty_required_factory_suite_fails(self):
        shutil.rmtree(self.root/'factory/executor/tests')
        (self.root/'factory/gateway/tests/test_same_name.py').unlink()
        _,groups=self.run_checks()
        for name in ('executor','gateway'):self.assertFalse(next(g for g in groups if g['id']==name)['passed'])

    def test_timeout_and_missing_command_fail(self):
        (self.root/'factory/scripts/build-refine.cjs').write_text('setTimeout(()=>{},10000);')
        (self.root/'factory/scripts/build-track.cjs').unlink()
        _,groups=self.run_checks(timeout=1)
        for name in ('generator.refine','generator.track'):self.assertFalse(next(g for g in groups if g['id']==name)['passed'])


if __name__=='__main__':unittest.main()
