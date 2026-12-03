"""Workflow review metadata never adopts unreviewed files or changes other settings."""
import runpy
import tomllib
import unittest
align=runpy.run_path('factory/scripts/resume-operational.py')['align_workflow_pins']


class Pins(unittest.TestCase):
    def setUp(self):
        self.hashes={k:'a'*64 for k in ('refine','reserve','collect','track')}
        self.text='runner_image = "unchanged-image"\n[workflow_hashes]\n'+''.join(k+' = "'+'b'*64+'"\n' for k in self.hashes)+'\n[credentials]\nrefine = "unchanged-credential-path"\n'

    def test_only_hash_table_changes_and_alignment_is_idempotent(self):
        output=align(self.text,self.hashes)
        expected=tomllib.loads(self.text);expected['workflow_hashes']=self.hashes
        self.assertEqual(tomllib.loads(output),expected)
        self.assertEqual(align(output,self.hashes),output)

    def test_incomplete_or_unbounded_hashes_and_missing_existing_table_are_refused(self):
        for hashes in ({'refine':'a'*64},{**self.hashes,'refine':'invalid'}):
            with self.assertRaises(ValueError):align(self.text,hashes)
        with self.assertRaises(ValueError):align('runner_image="same"\n',self.hashes)
