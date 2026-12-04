"""Dependency transport validates pins and bytes before importing image data."""
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[3]


class DependencyPackage(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
        spec=importlib.util.spec_from_file_location('dependency_package',ROOT/'factory/containers/package-dependencies.py')
        self.module=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.module)
        self.images={'runner':'factory-runner@sha256:'+'a'*64}
        self.archive=self.root/'images.tar';self.archive.write_bytes(b'fixture image archive')
        self.record={'version':1,'images':self.images,'bytes':self.archive.stat().st_size,'sha256':self.module.digest(self.archive)}
        self.calls=[]

    def run_package(self,record=None,missing=True):
        if record is not None:(self.root/'manifest.json').write_text(json.dumps(record))
        def call(argv,**kwargs):
            args=argv[3:];self.calls.append(args)
            if args[:2]==['context','inspect']:
                return json.dumps([{'Endpoints':{'docker':{'Host':f'unix:///run/user/{self.module.os.getuid()}/docker.sock'}}}]).encode()
            if args[0]=='info':return b'["name=rootless"]'
            if args[:2]==['image','inspect'] and missing and not any(c[:2]==['image','load'] for c in self.calls):
                raise subprocess.CalledProcessError(1,argv)
            if args[:2]==['image','inspect']:return json.dumps([{'Id':args[2].split('@')[1]}]).encode()
            return b'[]'
        def run(argv,**kwargs):self.calls.append(argv[3:])
        with patch('sys.argv',['package','ensure','--directory',str(self.root)]),patch.object(self.module,'references',return_value=self.images),patch.object(self.module.subprocess,'check_output',side_effect=call),patch.object(self.module.subprocess,'run',side_effect=run),patch('builtins.print'):
            self.module.main()

    def test_missing_images_load_verified_bundle_without_starting_services(self):
        self.run_package(self.record)
        self.assertTrue(any(c[:2]==['image','load'] for c in self.calls))
        self.assertFalse(any(c[0] in ('run','compose') for c in self.calls))

    def test_changed_bytes_or_pins_rejected_before_load(self):
        for change in ({'sha256':'b'*64},{'images':{'runner':'changed'}},{'bytes':1}):
            self.calls=[]
            with self.subTest(change=change),self.assertRaises(ValueError):self.run_package({**self.record,**change})
            self.assertFalse(any(c[:2]==['image','load'] for c in self.calls))

    def test_cached_images_need_no_archive_and_missing_bundle_is_actionable(self):
        self.run_package(missing=False)
        self.assertFalse(any(c[:2]==['image','load'] for c in self.calls))
        with self.assertRaisesRegex(ValueError,'Supply the portable dependency release'):self.run_package()


if __name__=='__main__':unittest.main()
