"""Native nested-file regression; run only in a fresh isolated CHOWN-only container.

Use a network-none, read-only runner image with /scratch mounted as a private
16 MiB tmpfs. No Engine socket or credentials are needed. This deliberately uses
the runner's private umask before the real UID-2000 ownership handoff.
"""
import json,os
from pathlib import Path
from factory.executor.task_files import export_bundle,import_bundle
from factory.executor.storage import Storage
root=Path('/scratch');source=root/'source';source.mkdir()
(source/'factory/tests').mkdir(parents=True);(source/'factory/tests/test_example.py').write_text('test source\n')
(source/'product').mkdir();(source/'product/index.html').write_text('game source\n')
bundle,receipt=export_bundle(source)
os.umask(0o077)
task=root/'task';import_bundle(bundle,receipt,task);task.chmod(0o755)
Storage._payload_owner(task)
_,result=export_bundle(task)
expected={x['path'] for x in receipt['manifest']};actual={x['path'] for x in result['manifest']}
print(json.dumps({'expected_entries':len(expected),'actual_entries':len(actual),'missing':sorted(expected-actual),'factory_mode':oct((task/'factory').stat().st_mode & 0o777)}))
assert actual==expected,'Nested source files were silently omitted'
