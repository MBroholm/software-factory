"""US1 negative cases precede implementation; no task code runs on this host."""
import copy
import tempfile
import subprocess
import uuid
import json
import unittest
from pathlib import Path
from support import Clock


def policy():
    return {'version':1,'policy_id':'fixture','repository':'test/fixture','target_kind':'isolated-test',
            'reviewed_revision':'a'*40,'qualifying_paths':['**'],'existing_test_paths':['tests/**'],
            'excluded_paths':['build/**'],'agent_image':'agent@sha256:'+'b'*64,
            'limits':{'cpu':0.5,'memory_mb':128,'pids':32,'scratch_bytes':1048576,'output_bytes':1048576,'stage_timeout':60},
            'suites':[{'id':'unit','argv':['/usr/local/bin/python','-m','unittest'], 'cwd':'.',
                       'image':'verifier@sha256:'+'c'*64,'adapter':'unittest-json','minimum_tests':2,
                       'allowed_skipped_tests':['test.optional'],'timeout':30,'environment':{},'offline_prerequisites':[]}]}


def report(**changes):
    value={'discovered':2,'executed':2,'passed':2,'failed':0,'errored':0,'skipped':0,'skipped_test_ids':[],
           'test_ids':['test.one','test.two']}
    return {**value,**changes}


class VerificationRules(unittest.TestCase):
    def test_private_policy_file_hash_and_documentation_target(self):
        from factory_runner.verification import Policy,classify_changes
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);task=root/'task';task.mkdir();path=root/'policy.json'
            p=policy();p['qualifying_paths']=['docs/**'];path.write_text(json.dumps(p));path.chmod(0o600)
            approved=Policy.from_mapping(p)
            loaded=Policy.load(path,expected_hash=approved.policy_hash,repository='test/fixture',target_kind='isolated-test',task_root=task)
            self.assertEqual(loaded.policy_hash,approved.policy_hash)
            changed=[{'path':'docs/guide.md','mode':0o644,'kind':'file','sha256':'a'*64}]
            self.assertTrue(classify_changes(loaded.data,[],changed)['qualifying'])
            self.assertFalse(classify_changes(loaded.data,[],[{**changed[0],'path':'code.py'}])['qualifying'])
            p['suites'][0]['minimum_tests']=1;path.write_text(json.dumps(p))
            with self.assertRaises(ValueError):Policy.load(path,expected_hash=approved.policy_hash,repository='test/fixture',target_kind='isolated-test')
            path.chmod(0o644)
            with self.assertRaises(ValueError):Policy.load(path,expected_hash=approved.policy_hash,repository='test/fixture',target_kind='isolated-test')
            with self.assertRaises(FileNotFoundError):Policy.load(root/'missing',expected_hash=approved.policy_hash,repository='test/fixture',target_kind='isolated-test')

    def test_policy_rejects_agent_overrides_missing_suites_and_unsafe_commands(self):
        from factory_runner.verification import Policy
        Policy.from_mapping(policy())
        invalid=[]
        for key,value in (('suites',[]),('version',99),('command','true'),('target_kind','unknown')):
            invalid.append({**policy(),key:value})
        for key,value in (('minimum_tests',0),('argv','true'),('cwd','../host'),('image','latest'),
                          ('allowed_skipped_tests',['*']),('timeout',0),('adapter','agent-says-passed')):
            p=policy();p['suites'][0][key]=value;invalid.append(p)
        for p in invalid:
            with self.subTest(policy=p),self.assertRaises(ValueError):Policy.from_mapping(p)

    def test_passed_only_threshold_and_explicit_stable_skips(self):
        from factory_runner.verification import evaluate_suite
        suite=policy()['suites'][0]
        self.assertEqual(evaluate_suite(suite,report(),exit_code=0)['verdict'],'passed')
        mixed=report(discovered=3,skipped=1,skipped_test_ids=['test.optional'],test_ids=['test.one','test.two','test.optional'])
        self.assertEqual(evaluate_suite(suite,mixed,exit_code=0)['verdict'],'passed')
        failures=[report(passed=0,executed=0,discovered=0,test_ids=[]),
                  report(passed=0,executed=0,skipped=2,skipped_test_ids=['test.one','test.two']),
                  report(passed=1,executed=1,discovered=3,skipped=2,skipped_test_ids=['test.optional','unknown'],test_ids=['test.one','test.optional','unknown']),
                  report(discovered=100),report(skipped=1),report(errored=1),report(failed=1),
                  report(test_ids=['test.one','test.one']),report(passed=True)]
        for r in failures:
            with self.subTest(report=r):self.assertNotEqual(evaluate_suite(suite,r,exit_code=0)['verdict'],'passed')
        for change in ({'exit_code':1},{'exit_code':None},{'timeout':True}):
            with self.subTest(change=change):self.assertNotEqual(evaluate_suite(suite,report(),**{'exit_code':0,**change})['verdict'],'passed')

    def test_change_and_flag_rules_preserve_original_baseline(self):
        from factory_runner.verification import classify_changes
        p=policy()
        baseline=[{'path':'tests/old.py','mode':0o644,'kind':'file','sha256':'a'*64},
                  {'path':'code.py','mode':0o644,'kind':'file','sha256':'b'*64}]
        self.assertFalse(classify_changes(p,baseline,baseline)['qualifying'])
        candidate=[baseline[1],{'path':'tests/new.py','mode':0o644,'kind':'file','sha256':'a'*64}]
        result=classify_changes(p,baseline,candidate)
        self.assertEqual(result['flagged_paths'],['tests/new.py','tests/old.py'])
        self.assertTrue(result['qualifying'])
        new_only=baseline+[{'path':'tests/new.py','mode':0o644,'kind':'file','sha256':'d'*64}]
        self.assertEqual(classify_changes(p,baseline,new_only)['flagged_paths'],[])
        automation=baseline+[{'path':'.github/workflows/ci.yml','mode':0o644,'kind':'file','sha256':'d'*64}]
        self.assertTrue(classify_changes(p,baseline,automation)['flagged_paths'])
        type_change=[{**baseline[0],'kind':'symlink','target':'../code.py'},baseline[1]]
        self.assertIn('tests/old.py',classify_changes(p,baseline,type_change)['flagged_paths'])
        empty_directory=baseline+[{'path':'empty','mode':0o755,'kind':'directory'}]
        self.assertFalse(classify_changes(p,baseline,empty_directory)['qualifying'])

    def test_source_mutation_missing_evidence_and_descendants_cannot_pass(self):
        from factory_runner.verification import verification_verdict
        good={'suites':[{'verdict':'passed'}],'before':'a'*64,'after':'a'*64,
              'all_stopped_normally':True,'qualifying':True,'cancelled':False}
        self.assertEqual(verification_verdict(**good),'passed')
        for change in ({'suites':[]},{'before':'a'*64,'after':'b'*64},{'all_stopped_normally':False},
                       {'qualifying':False},{'cancelled':True},{'suites':[{'verdict':'incomplete'}]}):
            with self.subTest(change=change):self.assertNotEqual(verification_verdict(**{**good,**change}),'passed')


class CandidateSafety(unittest.TestCase):
    def test_plumbing_commit_does_not_run_hooks_or_filters(self):
        from factory_runner.git import CandidateRepository
        from factory.executor.task_files import export_bundle
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);repo=root/'repo';task=root/'task';task.mkdir()
            subprocess.run(['git','init','--bare',str(repo)],check=True,capture_output=True)
            store=CandidateRepository(repo)
            base=store.empty_base()
            (task/'code.py').write_text('print(1)\n')
            (task/'.gitattributes').write_text('* filter=evil\n')
            hook=repo/'hooks/pre-commit';hook.write_text('#!/bin/sh\ntouch '+str(root/'hook-ran')+'\n');hook.chmod(0o755)
            subprocess.run(['git','--git-dir',str(repo),'config','filter.evil.clean','touch '+str(root/'filter-ran')],check=True)
            bundle,receipt=export_bundle(task)
            result=store.candidate(base,bundle,receipt,attempt='fixture',repository='test/fixture',issue=1,predecessor=None)
            self.assertFalse((root/'hook-ran').exists());self.assertFalse((root/'filter-ran').exists())
            self.assertNotEqual(result['candidate_sha'],base)
            exported,again=store.export(result['candidate_sha'])
            self.assertEqual(again['manifest'],receipt['manifest'])
            self.assertEqual(store.manifest(base),[])


class VerificationEvidence(unittest.TestCase):
    def test_immutable_records_exact_candidate_and_abnormal_recovery(self):
        from factory_runner.verification import Policy, VerificationService
        from factory_runner.ledger import Ledger
        from factory_runner.contracts import digest
        p=Policy.from_mapping(policy());attempt=str(uuid.uuid4())
        candidate={'attempt_id':attempt,'repository':'test/fixture','candidate_sha':'a'*40,'tree_id':'b'*40,
                   'content_hash':'c'*64,'baseline_manifest':[],
                   'manifest':[{'path':'code.py','mode':0o644,'kind':'file','sha256':'d'*64}]}
        candidate['content_hash']=digest(candidate['manifest'])
        class Executor:
            def execute_verification(self,candidate,suite,limits,deadline):
                ref={'job_id':str(uuid.uuid4()),'deployment_id':str(uuid.uuid4()),'attempt_id':attempt,
                     'generation':1,'stage':'verification','configuration_hash':'e'*64}
                proof={'backend':'docker-v1','execution':ref,'daemon_id':'fixture','daemon_session':'fixture',
                       'container_id':'f'*64,'descendants_terminated':True,
                       'inspection':{'sha256':'1'*64,'running':False,'finished_at':'2026-11-29T20:00:00Z','exit_code':0,'oom_killed':False},
                       'evidence_path':'normal','supervisor_receipt':{'job_id':ref['job_id'],'configuration_hash':'e'*64,'sha256':'2'*64,'descendants_terminated':True}}
                return {'execution':ref,'stopped_proof':proof,'argv':suite['argv'],'cwd':suite['cwd'],
                        'started_at':10,'ended_at':11,'exit_code':0,'signal':None,'timeout':False,
                        'report':json.dumps({'version':1,'events':[{'id':'test.one','outcome':'passed'},{'id':'test.two','outcome':'passed'}]}).encode(),
                        'output_hash':'3'*64,'log_id':str(uuid.uuid4()),'source_before':candidate['content_hash'],'source_after':candidate['content_hash'],
                        'image':suite['image'],'environment':'fake executor'}
        with tempfile.TemporaryDirectory() as folder:
            service=VerificationService(Ledger(Path(folder)/'db'),Executor(),clock=lambda:10)
            record=service.verify(candidate,p,deadline=30)
            self.assertEqual(record['verdict'],'passed')
            service.require_publishable(record,candidate,p)
            with self.assertRaises(ValueError):service._record(record)
            with self.assertRaises(ValueError):service.require_publishable(record,{**candidate,'content_hash':'f'*64},p)
            edited=copy.deepcopy(record);edited['suites'][0]['counts']['passed']=100
            with self.assertRaises(ValueError):service.require_publishable(edited,candidate,p)
            original=service.executor.execute_verification
            def mutated(*args,**kwargs):
                receipt=original(*args,**kwargs);receipt['source_after']='d'*64;return receipt
            service.executor.execute_verification=mutated
            self.assertNotEqual(service.verify(candidate,p,deadline=30)['verdict'],'passed')
            for problem in ('missing-tool','missing-dependency','timeout','fabricated-stdout','background-descendant','abnormal-supervisor'):
                def rejected(*args,problem=problem,**kwargs):
                    if problem in ('missing-tool','missing-dependency'):raise FileNotFoundError(problem)
                    receipt=original(*args,**kwargs)
                    if problem=='timeout':receipt['timeout']=True
                    elif problem=='fabricated-stdout':receipt['report']=b'All tests passed!'
                    elif problem=='background-descendant':receipt['stopped_proof']['descendants_terminated']=False
                    elif problem=='abnormal-supervisor':
                        proof=receipt['stopped_proof'];proof['evidence_path']='abnormal';proof.pop('supervisor_receipt')
                        proof['executor_recovery_receipt']={'job_id':proof['execution']['job_id'],'configuration_hash':'e'*64,
                            'container_id':'f'*64,'inspection_hash':'1'*64,'namespace_terminated':True,'sha256':'4'*64}
                    return receipt
                service.executor.execute_verification=rejected
                with self.subTest(problem=problem):
                    record=service.verify(candidate,p,deadline=30)
                    self.assertNotEqual(record['verdict'],'passed')
                    with self.assertRaises(ValueError):service.require_publishable(record,candidate,p)


class ReportAdapters(unittest.TestCase):
    def test_machine_reports_ignore_stdout_and_count_stable_events(self):
        from factory_runner.verification_adapters import parse_report
        raw=json.dumps({'version':1,'events':[{'id':'x.one','outcome':'passed'},{'id':'x.optional','outcome':'skipped'}]}).encode()
        result=parse_report('unittest-json',raw)
        self.assertEqual(result['passed'],1);self.assertEqual(result['skipped_test_ids'],['x.optional'])
        for raw in (b'All 100 tests passed!', b'{"version":1,"events":[],"events":[]}',
                    b'{"version":1,"events":[{"id":"x","outcome":"passed"},{"id":"x","outcome":"passed"}]}'):
            with self.assertRaises(ValueError):parse_report('unittest-json',raw)
        xml=b'<testsuite><testcase classname="x" name="one"/><testcase classname="x" name="optional"><skipped/></testcase></testsuite>'
        self.assertEqual(parse_report('junit-xml',xml),result)
        with self.assertRaises(ValueError):parse_report('junit-xml',b'<!DOCTYPE x [<!ENTITY e SYSTEM "file:///secret">]><testsuite/>')
