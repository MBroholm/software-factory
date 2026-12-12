"""Nested task contents survive the private runner umask; read errors are fatal."""
import errno
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from factory.executor import task_files as module


class NestedSnapshots(unittest.TestCase):
    def test_private_umask_import_retains_nested_files_and_searchable_directories(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);source=root/'source'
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
        with tempfile.TemporaryDirectory() as temporary:
            def fail_walk(*args,**kwargs):
                kwargs['onerror'](PermissionError(errno.EACCES,'synthetic denied directory'))
                yield
            with patch.object(module.os,'fwalk',side_effect=fail_walk):
                with self.assertRaises(PermissionError):module.export_bundle(temporary)


class StageBundles(unittest.TestCase):
    def test_wrapping_matches_previous_filesystem_path_under_private_umask(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source"
            (source / "nested/empty").mkdir(parents=True)
            (source / "nested/run.py").write_text("print('ø')\n")
            (source / "nested/run.py").chmod(0o755)
            (source / "link").symlink_to("nested/run.py")
            data, receipt = module.export_bundle(source)
            context = {"attempt_id": "fixture", "stage": "agent"}
            previous = os.umask(0o077)
            try:
                old = root / "old"
                old.mkdir()
                module.import_bundle(data, receipt, old / "task")
                (old / "context.json").write_text(module.canonical(context))
                expected = module.export_bundle(old)
                actual = module.stage_bundle(data, receipt, context)
            finally:
                os.umask(previous)
            self.assertEqual(actual, expected)
            module.import_bundle(*actual, root / "new")
            self.assertEqual((root / "new/task/link").read_bytes(),
                             (source / "nested/run.py").read_bytes())

    def test_implicit_parents_and_empty_task_are_preserved(self):
        import hashlib
        import io
        import tarfile
        for name in (None, "nested/deep/file"):
            with self.subTest(name=name):
                output = io.BytesIO()
                with tarfile.open(fileobj=output, mode="w", format=tarfile.USTAR_FORMAT) as archive:
                    if name:
                        info = tarfile.TarInfo(name)
                        info.mode = 0o644
                        info.size = 1
                        archive.addfile(info, io.BytesIO(b"x"))
                data = output.getvalue()
                manifest = [] if name is None else [{"path": name, "mode": 0o644,
                    "kind": "file", "sha256": hashlib.sha256(b"x").hexdigest()}]
                receipt = {"manifest": manifest, "file_count": len(manifest),
                           "bundle_sha256": hashlib.sha256(data).hexdigest(), "byte_count": len(data)}
                with tempfile.TemporaryDirectory() as temporary:
                    root = Path(temporary)
                    module.import_bundle(data, receipt, root / "task")
                    (root / "context.json").write_text("{}")
                    self.assertEqual(module.stage_bundle(data, receipt, {}), module.export_bundle(root))

    def test_bad_receipt_and_envelope_limits_are_refused(self):
        with tempfile.TemporaryDirectory() as temporary:
            data, receipt = module.export_bundle(temporary)
            with self.assertRaises(ValueError):
                module.stage_bundle(data, {**receipt, "bundle_sha256": "0" * 64}, {})
            # Keep the empty input valid under the smaller test limits, so the
            # rejection must come from the newly added envelope/context.
            validate = module.validate_bundle
            with patch.object(module, "MAX_FILES", 1), patch.object(
                module, "validate_bundle",
                side_effect=lambda d, r: validate(d, r, max_files=1),
            ):
                with self.assertRaisesRegex(ValueError, "task snapshot limit exceeded"):
                    module.stage_bundle(data, receipt, {})
            with patch.object(module, "MAX_BYTES", len(data)), patch.object(
                module, "validate_bundle",
                side_effect=lambda d, r: validate(d, r, max_bytes=len(data)),
            ):
                with self.assertRaisesRegex(ValueError, "bundle limit exceeded"):
                    module.stage_bundle(data, receipt, {"large": "x" * len(data)})


if __name__=='__main__':unittest.main()
