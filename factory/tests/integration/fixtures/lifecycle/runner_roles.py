"""Trusted native runner role reads; no checkout, task execution or publication."""
import json
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
from factory_runner.config import secret
from factory_runner.git import ScopedGitTransport,CandidateRepository
from factory_runner.github_broker import GitHubTransport

repo='MBroholm/software-factory-test';roles=Path('/run/factory/roles')
if secret(roles/'orchestrator.token')==secret(roles/'git.token'):raise ValueError('distinct roles required')
status,ref=GitHubTransport(repo,roles/'orchestrator.token').request('GET','git/ref/heads/main')
if status!=200:raise ValueError('native runner REST read refused')
with tempfile.TemporaryDirectory() as folder:
    root=Path(folder);store=root/'objects.git'
    config=SimpleNamespace(repository=repo,paths={'work':root,'checkout':root},credentials={'github_git':roles/'git.token'})
    transport=ScopedGitTransport(config)
    subprocess.run(['git','init','--bare',str(store)],check=True,env=transport.env(False),
        stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,timeout=5)
    candidates=CandidateRepository(store)
    transport.fetch_base({'repository':repo,'base_sha':ref['object']['sha']},candidates)
    data,receipt=candidates.export(ref['object']['sha'])
    if not receipt['file_count'] or not data:raise ValueError('native inert source export unavailable')
print(json.dumps({'passed':True,'native_runner_role_reads':True,'source_import':True,'task_code_executed':False,
    'git_version':subprocess.check_output(['git','--version']).decode().strip(),'external_writes':0}))
