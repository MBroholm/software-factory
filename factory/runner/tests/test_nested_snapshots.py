"""Nested task contents survive the private runner umask; read errors are fatal."""
import errno
from importlib import import_module
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))


class NestedSnapshots(unittest.TestCase):
    modules=('factory_runner.task_files','factory.executor.task_files')

    def test_private_umask_import_retains_nested_files_and_searchable_directories(self):
        for name in self.modules:
            with self.subTest(module=name),tempfile.TemporaryDirectory() as temporary:
                module=import_module(name);root=Path(temporary);source=root/'source'
                (source/'factory/tests/deep').mkdir(parents=True)
                (source/'factory/tests/deep/test_example.py').write_text('fixture source\n')
                (source/'product').mkdir();(source/'product/index.html').write_text('game fixture\n')
                data,receipt=module.export_bundle(source)
                previous=os.umask(0o077)
                try:module.import_bundle(data,receipt,root/'task')
                finally:os.umask(previous)
                self.assertEqual((root/'task').stat().st_mode & 0o777,0o700)
                for folder in ('factory','factory/tests','factory/tests/deep','product'):
                    self.assertEqual((root/'task'/folder).stat().st_mode & 0o777,0o755)
                self.assertEqual(module.export_bundle(root/'task')[1]['manifest'],receipt['manifest'])

    def test_unreadable_directory_cannot_be_exported_as_an_empty_directory(self):
        for name in self.modules:
            with self.subTest(module=name),tempfile.TemporaryDirectory() as temporary:
                module=import_module(name)
                def fail_walk(*args,**kwargs):
                    kwargs['onerror'](PermissionError(errno.EACCES,'synthetic denied directory'))
                    yield
                with patch.object(module.os,'fwalk',side_effect=fail_walk):
                    with self.assertRaises(PermissionError):module.export_bundle(temporary)


if __name__=='__main__':unittest.main()
