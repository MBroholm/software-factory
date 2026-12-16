"""Real disposable bare remotes prove QA updates are leased fast-forwards."""
from contextlib import contextmanager
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
import support
from unittest.mock import patch
from factory_runner.git import Git,CandidateRepository
from factory.executor.task_files import export_bundle


class ReviewGit(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);self.root=Path(temp.name)
        self.store=self.root/'store';self.remote=self.root/'remote'
        for p in (self.store,self.remote):subprocess.run(['git','init','--bare',str(p)],check=True,capture_output=True)
        self.repo=CandidateRepository(self.store);self.base=self.repo.empty_base();self.old=self.candidate('first',self.base)
        self.real_run=subprocess.run;self.real_popen=subprocess.Popen
        subprocess.run(['git','--git-dir',str(self.store),'push',str(self.remote),self.old['candidate_sha']+':refs/heads/issue-1'],check=True,capture_output=True)
        self.new=self.candidate('second',self.old['candidate_sha'])
        self.p={'repository':'fixture/repository','branch':'issue-1','review':{'head_sha':self.old['candidate_sha']}}
        self.git=Git(SimpleNamespace(work_root=self.root,checkout=self.root,git_helper=''))

    def candidate(self,text,parent):
        task=self.root/text;task.mkdir();(task/'code.py').write_text(text)
        bundle,receipt=export_bundle(task)
        return self.repo.candidate(self.base,bundle,receipt,attempt=text,repository='fixture/repository',issue=1,predecessor='prior',parent_sha=parent)

    def local(self,args):return [str(self.remote) if a=='https://github.com/fixture/repository.git' else a for a in args]
    @contextmanager
    def transport(self):
        with patch('factory_runner.git.subprocess.run',side_effect=lambda args,**kw:self.real_run(self.local(args),**kw)),patch('factory_runner.git.subprocess.Popen',side_effect=lambda args,**kw:self.real_popen(self.local(args),**kw)):
            yield

    @contextmanager
    def dispatch(self):yield True

    def head(self):return self.real_run(['git','--git-dir',str(self.remote),'rev-parse','refs/heads/issue-1'],check=True,capture_output=True,text=True).stdout.strip()

    def test_exact_verified_descendant_advances_existing_branch(self):
        with self.transport():self.assertEqual(self.git.push_candidate(self.p,self.new,self.dispatch),self.new['candidate_sha'])
        self.assertEqual(self.head(),self.new['candidate_sha'])
        self.assertEqual(self.repo.run(['rev-parse',self.new['candidate_sha']+'^']).decode().strip(),self.old['candidate_sha'])

    def test_foreign_head_and_non_descendant_never_overwrite(self):
        wrong={**self.p,'review':{'head_sha':self.base}}
        with self.transport(),self.assertRaises(ValueError):self.git.push_candidate(wrong,self.new,self.dispatch)
        unrelated=self.candidate('sibling',self.base)
        with self.transport(),self.assertRaises(ValueError):self.git.push_candidate(self.p,unrelated,self.dispatch)
        self.assertEqual(self.head(),self.old['candidate_sha'])

    def test_branch_rewind_between_observation_and_push_is_rejected(self):
        @contextmanager
        def changed():
            self.real_run(['git','--git-dir',str(self.remote),'update-ref','refs/heads/issue-1',self.base],check=True,capture_output=True)
            yield True
        with self.transport(),self.assertRaises(RuntimeError):self.git.push_candidate(self.p,self.new,changed)
        self.assertEqual(self.head(),self.base)
