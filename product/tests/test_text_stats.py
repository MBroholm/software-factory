"""Test the public command with real files."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]


class TextStatsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "input.txt"

    def run_command(self, path):
        return subprocess.run(
            [sys.executable, "-B", "-m", "product.text_stats", str(path)],
            cwd=ROOT, capture_output=True, text=True,
        )

    def assert_counts(self, text, lines, words, characters):
        self.path.write_bytes(text.encode("utf-8"))
        result = self.run_command(self.path)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        counts = json.loads(result.stdout)
        self.assertEqual(counts, dict(lines=lines, words=words, characters=characters))
        self.assertTrue(all(type(value) is int for value in counts.values()))
        self.assertEqual(len(result.stdout.splitlines()), 1)

    def assert_file_error(self, path):
        result = self.run_command(path)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("cannot read", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_empty(self):
        self.assert_counts("", 0, 0, 0)

    def test_multiple_lines(self):
        self.assert_counts("Hello world\nAgain", 2, 3, 17)

    def test_trailing_newline(self):
        self.assert_counts("Hello world\n!\n", 2, 3, 14)

    def test_whitespace(self):
        self.assert_counts(" \talpha  beta\t\n\n", 2, 2, 16)

    def test_unicode(self):
        self.assert_counts("café 世界 😀\n", 1, 3, 10)

    def test_crlf_preserved(self):
        self.assert_counts("a\r\nb\r", 2, 2, 5)

    def test_unicode_line_separator(self):
        self.assert_counts("a\u2028b", 2, 2, 3)

    def test_missing_file(self):
        self.assert_file_error(self.path)

    def test_directory(self):
        self.assert_file_error(Path(self.temp.name))

    def test_invalid_utf8(self):
        self.path.write_bytes(b"\xff")
        self.assert_file_error(self.path)


if __name__ == "__main__":
    unittest.main()
