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




class NodeProductTests(unittest.TestCase):
    setUp=RegressionCommand.setUp
    run_checks=RegressionCommand.run_checks
    def node_test(self,body):
        path=self.root/'product/game.test.mjs';path.parent.mkdir(exist_ok=True)
        path.write_text("import test from 'node:test';\nimport assert from 'node:assert/strict';\n"+body)
        return path

    def test_node_only_product_runs_named_tests_without_optional_skip(self):
        self.node_test("test('score',()=>assert.equal(2+3,5));\ntest('turn',()=>assert.equal(1,1));")
        report,groups=self.run_checks()
        self.assertTrue(all(g['passed'] for g in groups));counts=parse_report('unittest-json',json.dumps(report).encode())
        self.assertNotIn(regression.OPTIONAL_PRODUCT,counts['skipped_test_ids'])
        product=[e for e in report['events'] if e['id'].startswith('product.node.')]
        self.assertEqual(len(product),2);self.assertTrue(all(e['outcome']=='passed' for e in product))

    def test_failing_node_product_blocks_success_and_keeps_real_test_identity(self):
        self.node_test("test('broken scoring',()=>assert.equal(2+3,0));")
        report,groups=self.run_checks()
        self.assertFalse(next(g for g in groups if g['id']=='product')['passed'])
        self.assertTrue(any('broken scoring' in e['id'] and e['outcome']=='failed' for e in report['events']))
        self.assertTrue(next(g for g in groups if g['id']=='generator.track')['passed'])

    def test_empty_skipped_or_syntax_error_node_suite_is_not_certified(self):
        for body in ('',"test.skip('not run',()=>{});",'invalid syntax ?!'):
            with self.subTest(body=body):
                self.node_test(body);_,groups=self.run_checks()
                self.assertFalse(next(g for g in groups if g['id']=='product')['passed'])

    def test_python_and_node_product_suites_both_run(self):
        self.node_test("test('node case',()=>assert.equal(1,1));")
        path=self.root/'product/tests';path.mkdir();(path/'test_python.py').write_text(self.test)
        report,groups=self.run_checks()
        self.assertTrue(next(g for g in groups if g['id']=='product')['passed'])
        self.assertTrue(next(g for g in groups if g['id']=='product.node')['passed'])
        self.assertTrue(any(e['id'].startswith('product.test_python.') for e in report['events']))
        self.assertTrue(any('node case' in e['id'] for e in report['events']))

    def test_node_test_symlink_is_rejected(self):
        path=self.node_test("test('case',()=>{});");path.unlink();path.symlink_to(self.root/'not-a-test')
        _,groups=self.run_checks();self.assertFalse(next(g for g in groups if g['id']=='product')['passed'])


if __name__=='__main__':unittest.main()
