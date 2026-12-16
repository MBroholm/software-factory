"""Prompt edits reach execution and invalidate previous package receipts."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from factory.executor.prompts import coding_prompt
from factory.executor.preflight import executor_code_identity
from factory.executor.registry import Held


class CodingPrompt(unittest.TestCase):
    def test_edit_changes_prompt_and_package_identity(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'coding-agent.md'
            with patch('factory.executor.prompts.CODING_PROMPT', path):
                path.write_text('First instructions\n')
                first = executor_code_identity()
                self.assertEqual(coding_prompt({'task': 'example'}),
                                 'First instructions\n{"task":"example"}')
                path.write_text('Edited instructions\n')
                self.assertTrue(coding_prompt({}).startswith('Edited instructions\n'))
                self.assertNotEqual(first, executor_code_identity())
                path.write_text('  \n')
                with self.assertRaises(Held):
                    coding_prompt({})
