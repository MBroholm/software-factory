"""Image-owned acceptance tests for the first product utility task.

Run only in the credential-free, offline verifier. The baseline manifest is
generated from the reviewed repository revision and baked into this image.
"""
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest

ROOT=Path('/workspace')
BASELINE=Path('/opt/factory/product-checks/protected-baseline.json')


class TextStatisticsContract(unittest.TestCase):
    def invoke(self,path):
        return subprocess.run([sys.executable,'-B','-m','product.text_stats',str(path)],
            cwd=ROOT,env={'PATH':os.defpath,'HOME':'/tmp','PYTHONDONTWRITEBYTECODE':'1'},
            capture_output=True,text=True,timeout=5)

    def check_text(self,text):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'input.txt';path.write_text(text,encoding='utf-8')
            result=self.invoke(path)
        self.assertEqual(result.returncode,0,result.stderr)
        values=json.loads(result.stdout)
        self.assertEqual(values,{'lines':len(text.splitlines()),'words':len(text.split()),'characters':len(text)})
        self.assertTrue(all(type(v) is int for v in values.values()))

    def test_empty_file(self):self.check_text('')
    def test_ascii_text(self):self.check_text('Hello world\n')
    def test_multiple_lines(self):self.check_text('one two\nthree\n\n')
    def test_unicode(self):self.check_text('æøå café\n猫 🌍')
    def test_no_trailing_newline(self):self.check_text('one two')
    def test_blank_lines(self):self.check_text('\n\n')
    def test_whitespace_words(self):self.check_text('  one\ttwo\n three  ')

    def check_error(self,path):
        result=self.invoke(path)
        self.assertEqual(result.returncode,2)
        self.assertTrue(result.stderr.strip())
        self.assertNotIn('Traceback',result.stderr)

    def test_missing_file(self):
        with tempfile.TemporaryDirectory() as folder:self.check_error(Path(folder)/'missing.txt')

    def test_invalid_utf8(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'binary';path.write_bytes(b'\xff\xfe');self.check_error(path)

    def test_directory_input(self):
        with tempfile.TemporaryDirectory() as folder:self.check_error(Path(folder))

    def test_readme(self):
        text=(ROOT/'product/README.md').read_text(encoding='utf-8')
        self.assertIn('product.text_stats',text)

    def test_changes_are_confined_to_product(self):
        expected=json.loads(BASELINE.read_bytes())['files'];actual={}
        for path in ROOT.rglob('*'):
            name=path.relative_to(ROOT).as_posix()
            if name=='product' or name.startswith('product/'):continue
            info=path.lstat()
            if stat.S_ISDIR(info.st_mode):continue
            if stat.S_ISLNK(info.st_mode):
                content=os.readlink(path).encode();mode='120000'
            else:
                self.assertTrue(stat.S_ISREG(info.st_mode),name)
                content=path.read_bytes();mode='100755' if info.st_mode&0o111 else '100644'
            actual[name]={'mode':mode,'git_blob_sha1':hashlib.sha1(b'blob '+str(len(content)).encode()+b'\0'+content).hexdigest()}
        self.assertEqual(actual,expected,'Files outside product/ changed against the reviewed base')
