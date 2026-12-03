"""Exact Git object/mode baseline and pre-model output-size checks."""
import runpy
import unittest
baseline=runpy.run_path('factory/scripts/prepare-product-baseline.py')['baseline']

class Baseline(unittest.TestCase):
    def test_only_product_is_excluded_and_modes_and_blob_identity_are_preserved(self):
        tree=b'100755 blob '+b'a'*40+b' 12\ttool.py\0'+b'100644 blob '+b'b'*40+b' 20\tproduct/code.py\0'
        result,summary=baseline(tree,'c'*40,32*1024**2)
        self.assertEqual(result['files'],{'tool.py':{'mode':'100755','git_blob_sha1':'a'*40}})
        self.assertEqual(summary['source_bytes'],32)
    def test_undersized_budget_and_unsupported_or_unsafe_entries_are_refused(self):
        records=[b'100644 blob '+b'a'*40+b' 9999999\tREADME.md\0',
                 b'160000 commit '+b'a'*40+b' -\tmodule\0',b'100644 blob '+b'a'*40+b' 1\t../escape\0']
        for tree in records:
            with self.assertRaises(ValueError):baseline(tree,'c'*40,8*1024**2)
