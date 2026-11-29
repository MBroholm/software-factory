import json
from contextlib import nullcontext
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from support import payload, outcome
from factory_runner.contracts import digest, attempt_uuid, validate
from factory_runner.github import GitHub, jsjson
from factory_runner.config import Config, diagnostic, private
from factory_runner.git import Git
from factory_runner.codex import Codex

class GitHubContract(unittest.TestCase):
    def setUp(self):
        self.p=payload(); p=self.p
        issue={'number':1,'user':{'id':7},'state':'open','labels':[{'name':'Building'}],'title':'Fixture','body':'source'}
        source=jsjson({'title':issue['title'],'body':issue['body'],'owner_comments':[]})
        p['source']['source_digest']=digest(source)
        text=p['specification']; meta={'issue_number':1,'source_digest':digest(source),'captured_comment_ids':[],
          'last_included_owner_comment_id':0,'content_sha256':digest(text),'prompt_version':'v3','source_key':f'1:{digest(source)}:0:v3'}
        comment={'id':12,'user':{'id':7},'body':'<!-- factory:refinement:v1 '+jsjson(meta)+' -->\n'+text,
                 'created_at':'2026-11-27T09:00:00Z','updated_at':'2026-11-27T09:00:00Z'}
        p['source']['refinement_body_sha256']=digest(comment['body'])
        events=[{'id':42,'event':'labeled','label':{'name':'Approved'},'actor':{'id':7},'created_at':'2026-11-27T10:00:00Z'},
                {'id':43,'event':'unlabeled','label':{'name':'Approved'},'actor':{'id':7},'created_at':'2026-11-27T11:00:00Z'}]
        self.data={'issues/1':issue,'issues/1/comments?per_page=100&page=1':[comment],
                   'issues/1/events?per_page=100&page=1':events}
        marker={'id':13,'user':{'id':7},'body':'<!-- factory:attempt:v2 '+jsjson({'repository':p['repository'],'issue':1,'attempt':attempt_uuid(p),'initial_approval':42,'specification_digest':p['source']['specification_digest']})+' -->\nBuild',
          'created_at':'2026-11-27T11:00:00Z','updated_at':'2026-11-27T11:00:00Z'}
        self.data['issues/1/comments?per_page=100&page=1'].append(marker)
        self.gh=GitHub(SimpleNamespace(repository='test/fixture',owner_id=7),lambda path:self.data[path])
    def test_fresh_then_source_edited(self):
        self.assertTrue(self.gh.verify(self.p))
        self.data['issues/1']['body']='edited'
        with self.assertRaises(ValueError): self.gh.verify(self.p)
    def test_nonowner_and_ambiguous_approval(self):
        self.data['issues/1']['user']['id']=8
        with self.assertRaises(ValueError): self.gh.verify(self.p)
        self.data['issues/1']['user']['id']=7
        self.data['issues/1/events?per_page=100&page=1'][-1]['event']='labeled'
        with self.assertRaises(ValueError): self.gh.verify(self.p)
    def test_pagination_and_duplicate_detection(self):
        pages={'x?per_page=100&page=1':[{'id':i} for i in range(100)],'x?per_page=100&page=2':[{'id':100}]}
        self.gh.read=pages.__getitem__; self.assertEqual(len(self.gh.pages('x')),101)
        pages['x?per_page=100&page=2']=[{'id':0}]
        with self.assertRaises(ValueError): self.gh.pages('x')
    def test_canonical_authorization(self):
        p=payload(); p['authorization']['id']='another-id'
        with self.assertRaises(ValueError): validate('reservation',p)

    def test_derived_launch_rechecks_original_approval_and_exact_consumed_answer(self):
        from copy import deepcopy
        from factory_runner.questions import answer_claim, question_body
        p=deepcopy(self.p);id=attempt_uuid(p)
        a={'id':id,'payload':p,'result':{'id':id+'-result','question':{'text':'Which format?','context':'Choose approved format.'}}}
        question={'id':80,'body':question_body(a),'user':{'id':7},'created_at':'2026-11-27T11:00:00Z','updated_at':'2026-11-27T11:00:00Z'}
        answer={'id':90,'body':f'answer {id}-q1: Use JSON.\nscope: unchanged','user':{'id':7},'created_at':'2026-11-27T12:00:00Z','updated_at':'2026-11-27T12:00:00Z'}
        comments=self.data['issues/1/comments?per_page=100&page=1'];comments.extend([question,answer])
        claim=answer_claim(a,comments,7)
        p.update(predecessor=id,continuation=claim['continuation'])
        p['authorization']={'id':claim['authorization_id'],'kind':'answer','initial_approval_event':42,'approved_entered_at':'2026-11-27T13:00:00Z','references':[42,90],'approval_event':101}
        events=self.data['issues/1/events?per_page=100&page=1']
        events.extend([{'id':101,'event':'labeled','label':{'name':'Approved'},'actor':{'id':7},'created_at':'2026-11-27T13:00:00Z'}, {'id':102,'event':'unlabeled','label':{'name':'Approved'},'actor':{'id':7},'created_at':'2026-11-27T14:00:00Z'}])
        comments.append({'id':99,'user':{'id':7},'body':'<!-- factory:attempt:v2 '+jsjson({'repository':p['repository'],'issue':1,'attempt':attempt_uuid(p),'initial_approval':42,'specification_digest':p['source']['specification_digest']})+' -->\nBuild','created_at':'2026-11-27T14:00:00Z','updated_at':'2026-11-27T14:00:00Z'})
        self.assertTrue(self.gh.verify(p,marker_id=99))
        original=answer['body'];answer['body']='deleted/edited'
        with self.assertRaises(ValueError):self.gh.verify(p,marker_id=99)
        answer['body']=original;comments.append({**answer,'id':91})
        with self.assertRaises(ValueError):self.gh.verify(p,marker_id=99)

class GitContract(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        root=Path(self.temp.name); checkout=root/'checkout'; checkout.mkdir()
        self.run_git(['init','-b','main'],checkout)
        self.run_git(['config','user.name','Fixture'],checkout); self.run_git(['config','user.email','fixture@example.invalid'],checkout)
        (checkout/'fixture.txt').write_text('base\n');self.run_git(['add','fixture.txt'],checkout);self.run_git(['commit','-m','fixture'],checkout)
        self.run_git(['remote','add','origin','https://github.com/test/fixture.git'],checkout)
        self.config=SimpleNamespace(checkout=checkout,work_root=root/'private',git_helper=root/'helper')
        self.config.work_root.mkdir();self.git=Git(self.config);self.p=payload()
        self.p['base_sha']=self.run_git(['rev-parse','HEAD'],checkout)
        # Fake network only; all worktree/status/ancestry/snapshot operations use actual Git.
        self.original=self.git.run
        def adapter(args,path=None,transport=False,check=True):
            if args[0]=='fetch':
                (checkout/'.git'/'FETCH_HEAD').write_text(self.p['base_sha']+'\n');return ''
            if args[0]=='ls-remote':return ''
            return self.original(args,path,transport,check)
        self.git.run=adapter
    def run_git(self,args,path):
        return subprocess.run(['git',*args],cwd=path,capture_output=True,text=True,check=True).stdout.strip()
    def test_retry_without_predecessor_work_creates_fresh_worktree(self):
        predecessor = attempt_uuid(self.p)
        retry = {**self.p, 'predecessor': predecessor, 'authorization': {'kind': 'retry'}}
        attempt = 'fixture-retry'
        path = self.git.prepare(retry, attempt)
        self.assertEqual((path / 'fixture.txt').read_text(), 'base\n')
        self.assertEqual(self.git.snapshot(retry, attempt)['predecessor'], predecessor)

    def test_retry_without_manifest_refuses_existing_work(self):
        predecessor = attempt_uuid(self.p)
        path = self.git.prepare(self.p, predecessor)
        (path / 'retained.txt').write_text('keep\n')
        retry = {**self.p, 'predecessor': predecessor, 'authorization': {'kind': 'retry'}}
        with self.assertRaisesRegex(RuntimeError, 'owner recovery'):
            self.git.prepare(retry, 'fixture-retry')
        self.assertEqual((path / 'retained.txt').read_text(), 'keep\n')

    def test_retry_without_manifest_refuses_retained_invocation_artifacts(self):
        predecessor = attempt_uuid(self.p)
        (self.config.work_root / 'attempts' / predecessor).mkdir(parents=True)
        retry = {**self.p, 'predecessor': predecessor, 'authorization': {'kind': 'retry'}}
        with self.assertRaisesRegex(RuntimeError, 'owner recovery'):
            self.git.prepare(retry, 'fixture-retry')
    def test_worktree_attribution_dirty_snapshot_and_no_discard(self):
        id=attempt_uuid(self.p); path=self.git.prepare(self.p,id)
        (path/'fixture.txt').write_text('changed\n');(path/'new.txt').write_text('retained\n')
        manifest=self.git.snapshot(self.p,id); self.assertEqual(manifest['base_sha'],self.p['base_sha'])
        self.assertTrue((Path(manifest['artifacts'][0])/'changes.patch').read_text())
        with self.assertRaises(RuntimeError):self.git.push(self.p,id,manifest,lambda: nullcontext(True))
        self.assertEqual((path/'new.txt').read_text(),'retained\n')
        with self.assertRaises(RuntimeError):self.git.prepare(self.p,id)
    def test_push_dispatch_gate_runs_after_remote_read_and_can_prevent_spawn(self):
        from unittest.mock import patch
        attempt = attempt_uuid(self.p)
        path = self.git.prepare(self.p, attempt)
        (path/'fixture.txt').write_text('changed\n')
        self.git.commit_result(self.p, self.git.snapshot(self.p, attempt))
        manifest = self.git.snapshot(self.p, attempt)
        observed = []
        original = self.git.run

        def read(args, *positional, **keywords):
            if args[0] == 'ls-remote':
                observed.append('remote read')
            return original(args, *positional, **keywords)

        def deny_dispatch():
            self.assertEqual(observed, ['remote read'])
            return nullcontext(False)

        self.git.run = read
        with patch('factory_runner.git.subprocess.Popen', wraps=subprocess.Popen) as spawn:
            self.assertIsNone(self.git.push(self.p, attempt, manifest, deny_dispatch))
        self.assertFalse(any(call.args[0][:2] == ['git','push'] for call in spawn.call_args_list))

    def test_worker_preserves_conflicting_worktree_without_launching_agent(self):
        from fakes import Codex as FakeCodex, GitHub as FakeGitHub, Services
        from factory_runner.ledger import Ledger
        from factory_runner.worker import Worker

        attempt = attempt_uuid(self.p)
        path = self.git.prepare(self.p, 'previous-owner-work')
        conflict = path / 'retained.txt'
        conflict.write_text('preserve this work\n')
        ledger = Ledger(self.temp.name + '/ledger.db')
        ledger.reserve(attempt, self.p)
        ledger.accept(attempt, {'generation': 1, 'building': {
            'issue_number': 1, 'state': 'Building',
            'source_digest': self.p['source']['source_digest'], 'marker_comment_id': 77}})
        agent = FakeCodex(outcome())
        worker = Worker(ledger, FakeGitHub(self.p), self.git, agent, Services())
        worker.dispatch(attempt)
        worker.run(attempt)

        result = ledger.get(attempt)['result']
        self.assertEqual(result['outcome'], 'stuck')
        self.assertIn('owner recovery', result['stuck_reason'])
        self.assertTrue(result['stopped_proof']['cgroup_empty'])
        self.assertFalse(agent.prompts)
        self.assertEqual(conflict.read_text(), 'preserve this work\n')
        self.assertEqual(ledger.slot()['attempt_id'], attempt)

    def test_runner_commits_completed_linked_worktree(self):
        attempt=attempt_uuid(self.p)
        path=self.git.prepare(self.p,attempt)
        (path/'new.txt').write_text('verified result\n')
        self.git.commit_result(self.p,self.git.snapshot(self.p,attempt))
        manifest=self.git.snapshot(self.p,attempt)
        self.assertEqual(self.run_git(['status','--porcelain'],path),'')
        self.assertEqual(self.run_git(['show','HEAD:new.txt'],path),'verified result')
        self.assertEqual(self.git.validate_push_candidate(self.p,manifest),manifest['head_sha'])

    def test_empty_branch_refused(self):
        id=attempt_uuid(self.p);self.git.prepare(self.p,id);manifest=self.git.snapshot(self.p,id)
        with self.assertRaises(RuntimeError):self.git.push(self.p,id,manifest,lambda: nullcontext(True))
    def test_changed_remote_refused(self):
        id=attempt_uuid(self.p);path=self.git.prepare(self.p,id)
        self.run_git(['remote','set-url','origin','https://example.invalid/other.git'],path)
        with self.assertRaises(RuntimeError):self.git.push(self.p,id,self.git.snapshot(self.p,id),lambda: nullcontext(True))

    def test_continuation_reuses_only_unchanged_attributable_dirty_work(self):
        from copy import deepcopy
        id=attempt_uuid(self.p);path=self.git.prepare(self.p,id)
        (path/'fixture.txt').write_text('partial tracked work\n');(path/'new.txt').write_text('known untracked\n')
        manifest=self.git.snapshot(self.p,id);p=deepcopy(self.p);p.update(predecessor=id,manifest=manifest)
        p['authorization']['id']='answer:fixture:90';next=attempt_uuid(p)
        self.assertEqual(self.git.prepare(p,next),path)
        self.assertEqual((path/'fixture.txt').read_text(),'partial tracked work\n')
        self.assertEqual((path/'new.txt').read_text(),'known untracked\n')
        self.assertEqual(self.git.snapshot(p,next)['predecessor'],id)
    def test_modified_untracked_partial_work_holds_without_overwriting_snapshot(self):
        from copy import deepcopy
        id=attempt_uuid(self.p);path=self.git.prepare(self.p,id);(path/'new.txt').write_text('known\n')
        manifest=self.git.snapshot(self.p,id);artifact=Path(manifest['artifacts'][0])/'untracked.json';evidence=artifact.read_bytes()
        p=deepcopy(self.p);p.update(predecessor=id,manifest=manifest);p['authorization']['id']='answer:fixture:90'
        (path/'new.txt').write_text('unknown changes\n')
        with self.assertRaises(RuntimeError):self.git.prepare(p,attempt_uuid(p))
        self.assertEqual(artifact.read_bytes(),evidence);self.assertEqual((path/'new.txt').read_text(),'unknown changes\n')

class PrivateBoundary(unittest.TestCase):
    def test_diagnostic_canaries(self):
        text=diagnostic('raw secret-canary Bearer hidden github_pat_abc sk-secret',('secret-canary',))
        self.assertNotIn('secret-canary',text);self.assertNotIn('hidden',text);self.assertNotIn('github_pat_abc',text)
    def test_world_readable_config_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'config';p.write_text('');p.chmod(0o644)
            with self.assertRaises(ValueError): private(p)
    def test_codex_arguments_and_controlled_environment(self):
        with tempfile.TemporaryDirectory() as tmp:
            c=SimpleNamespace(work_root=Path(tmp),codex_home=Path(tmp)/'auth',model_id='explicit-model')
            captured={}
            class Pipe:
                def write(self,x): captured['prompt']=x
                def close(self): pass
            class Proc:
                stdin=Pipe()
                def __init__(self):
                    import io
                    self.stdout=io.BytesIO(b'bounded diagnostics')
                def wait(self):return 0
            def spawn(argv,**kwargs):
                captured.update(argv=argv,kwargs=kwargs)
                Path(argv[argv.index('--output-last-message')+1]).write_text(json.dumps(outcome()))
                return Proc()
            with patch('factory_runner.codex.subprocess.Popen',side_effect=spawn):
                Codex(c).run('approved input',Path(tmp),'attempt',nullcontext)
            self.assertEqual(captured['prompt'],b'approved input')
            self.assertIn('workspace-write',captured['argv']);self.assertIn('explicit-model',captured['argv'])
            self.assertNotIn('GITHUB_TOKEN',captured['kwargs']['env']);self.assertNotIn('resume',captured['argv'])
            self.assertIn('--ignore-user-config',captured['argv'])
    def test_packaged_schema_matches_reviewed_schema(self):
        root=Path(__file__).resolve().parents[1]
        self.assertEqual((root/'schemas/agent-result.json').read_bytes(),(root/'factory_runner/agent-result.json').read_bytes())
