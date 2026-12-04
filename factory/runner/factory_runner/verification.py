"""Protected policy and runner-owned verification decisions; no host test execution."""
from dataclasses import dataclass
import fnmatch
import json
import math
from pathlib import Path, PurePosixPath
import re
import time
import uuid
from .config import private
from .contracts import canonical, digest, strict_json, validate_execution
from .verification_adapters import parse_report


def _keys(value,expected):
    if not isinstance(value,dict) or set(value)!=set(expected):raise ValueError('unknown/missing protected policy field')


def _relative(value):
    if not isinstance(value,str) or not value or len(value)>1024 or '\\' in value or value.startswith('/') or '..' in PurePosixPath(value).parts:
        raise ValueError('relative policy path required')


@dataclass(frozen=True)
class Policy:
    encoded: str
    policy_hash: str

    @property
    def data(self):return json.loads(self.encoded)

    @classmethod
    def from_mapping(cls,value,*,ceilings=None):
        value=json.loads(canonical(value))
        _keys(value,('version','policy_id','repository','target_kind','reviewed_revision',
                     'qualifying_paths','existing_test_paths','excluded_paths','agent_image','limits','suites'))
        if type(value['version'])!=int or value['version']!=1:raise ValueError('unsupported verification policy')
        if not re.fullmatch(r'[A-Za-z0-9_.-]{1,100}',value['policy_id']):raise ValueError('invalid policy ID')
        if not re.fullmatch(r'[\w.-]+/[\w.-]+',value['repository']):raise ValueError('invalid policy repository')
        if value['target_kind'] not in ('isolated-test','operational'):raise ValueError('invalid policy target')
        if not re.fullmatch(r'[a-f0-9]{40}',value['reviewed_revision']):raise ValueError('reviewed revision required')
        image=lambda s:isinstance(s,str) and re.fullmatch(r'[A-Za-z0-9_./:-]+@sha256:[a-f0-9]{64}',s)
        if not image(value['agent_image']):raise ValueError('immutable agent image required')
        for name in ('qualifying_paths','existing_test_paths','excluded_paths'):
            paths=value[name]
            if not isinstance(paths,list) or len(paths)>100 or len(set(paths))!=len(paths):raise ValueError('bounded unique path globs required')
            for path in paths:_relative(path)
        if not value['qualifying_paths']:raise ValueError('qualifying path policy required')
        caps=ceilings or {'cpu':8,'memory_mb':8192,'pids':4096,'scratch_bytes':64*1024*1024,'output_bytes':64*1024*1024,'stage_timeout':1790}
        _keys(value['limits'],caps)
        for name,n in value['limits'].items():
            if isinstance(n,bool) or not isinstance(n,(int,float)) or not math.isfinite(n) or not 0<n<=caps[name]:raise ValueError('invalid/excessive execution limit')
            if name!='cpu' and type(n)!=int:raise ValueError('integer execution limit required')
        suites=value['suites']
        if not isinstance(suites,list) or not 0<len(suites)<=100:raise ValueError('required positive-count suite missing')
        ids=set()
        for suite in suites:
            suite.setdefault('allowed_skipped_tests',[])
            _keys(suite,('id','argv','cwd','image','adapter','minimum_tests','allowed_skipped_tests','timeout','environment','offline_prerequisites'))
            if not re.fullmatch(r'[A-Za-z0-9_.-]{1,100}',suite['id']) or suite['id'] in ids:raise ValueError('unique stable suite ID required')
            ids.add(suite['id'])
            argv=suite['argv']
            if not isinstance(argv,list) or not 0<len(argv)<=100 or any(not isinstance(a,str) or not a or len(a)>4096 or '\0' in a for a in argv):
                raise ValueError('bounded executable argv required')
            if not argv[0].startswith('/') or '..' in PurePosixPath(argv[0]).parts or Path(argv[0]).name in ('sh','bash','dash','zsh'):
                raise ValueError('explicit nonshell verifier executable required')
            _relative(suite['cwd'])
            if not image(suite['image']) or suite['adapter'] not in ('unittest-json','junit-xml'):raise ValueError('reviewed image/report adapter required')
            if type(suite['minimum_tests'])!=int or not 0<suite['minimum_tests']<=1000000:raise ValueError('positive passed-test minimum required')
            if type(suite['timeout'])!=int or not 0<suite['timeout']<=value['limits']['stage_timeout']:raise ValueError('bounded suite timeout required')
            skips=suite['allowed_skipped_tests']
            if not isinstance(skips,list) or len(skips)>10000 or len(set(skips))!=len(skips) or any(not isinstance(s,str) or not s or len(s)>1024 or any(c in s for c in '*?[]\n\r') for s in skips):
                raise ValueError('explicit stable skip IDs required')
            env=suite['environment']
            if not isinstance(env,dict) or len(env)>32 or any(not re.fullmatch(r'[A-Z][A-Z0-9_]{0,63}',k) or re.search(r'TOKEN|SECRET|PASSWORD|CREDENTIAL',k) or not isinstance(v,str) or len(v)>4096 or '\0' in v for k,v in env.items()):
                raise ValueError('bounded nonsecret environment required')
            prerequisites=suite['offline_prerequisites']
            if not isinstance(prerequisites,list) or len(prerequisites)>100:raise ValueError('bounded offline prerequisites required')
            for path in prerequisites:_relative(path)
        encoded=canonical(value)
        return cls(encoded,digest(encoded))

    @classmethod
    def load(cls,path,*,expected_hash,repository,target_kind,task_root=None,ceilings=None):
        path=Path(path);private(path)
        if task_root and path.resolve().is_relative_to(Path(task_root).resolve()):raise ValueError('policy must be outside task files')
        value=cls.from_mapping(strict_json(path.read_bytes()),ceilings=ceilings)
        if value.policy_hash!=expected_hash or value.data['repository']!=repository or value.data['target_kind']!=target_kind:
            raise ValueError('protected policy identity/hash mismatch')
        return value


def evaluate_suite(suite,report,*,exit_code,timeout=False):
    def verdict(kind,reason):return {'verdict':kind,'reason':reason,'counts':report}
    required={'discovered','executed','passed','failed','errored','skipped','skipped_test_ids','test_ids'}
    if not isinstance(report,dict) or set(report)!=required:return verdict('incomplete','missing canonical report')
    for field in required-{'skipped_test_ids','test_ids'}:
        if type(report[field])!=int or not 0<=report[field]<=1000000:return verdict('incomplete','invalid test count')
    for field in ('test_ids','skipped_test_ids'):
        ids=report[field]
        if not isinstance(ids,list) or any(not isinstance(i,str) or not i or len(i)>1024 for i in ids) or len(set(ids))!=len(ids):
            return verdict('incomplete','missing/duplicate stable test identities')
    if (report['executed']!=report['passed']+report['failed']+report['errored'] or
        report['discovered']!=report['executed']+report['skipped'] or
        len(report['test_ids'])!=report['discovered'] or len(report['skipped_test_ids'])!=report['skipped'] or
        not set(report['skipped_test_ids'])<=set(report['test_ids'])):
        return verdict('incomplete','inconsistent test counts/identities')
    if timeout or type(exit_code)!=int or exit_code!=0:return verdict('failed','suite failed, timed out or has unknown exit state')
    if report['failed'] or report['errored']:return verdict('failed','failed or errored tests')
    if not set(report['skipped_test_ids'])<=set(suite.get('allowed_skipped_tests',[])):return verdict('failed','unapproved skipped test')
    if report['passed']<suite['minimum_tests']:return verdict('failed','insufficient passed tests')
    return verdict('passed',None)


def classify_changes(policy,baseline,candidate):
    original={i['path']:i for i in baseline};current={i['path']:i for i in candidate}
    changed=sorted(p for p in original.keys()|current.keys() if original.get(p)!=current.get(p))
    matches=lambda path,globs:any(fnmatch.fnmatchcase(path,pattern) for pattern in globs)
    qualifying=[p for p in changed if (current.get(p) or original[p])['kind']!='directory'
                and matches(p,policy['qualifying_paths']) and not matches(p,policy['excluded_paths'])]
    flags={p for p in changed if p.startswith('.github/') or (p in original and matches(p,policy['existing_test_paths']))}
    if any(p not in current and matches(p,policy['existing_test_paths']) for p in original):
        # A deleted test may have moved outside the test globs and changed content.
        # Retain all added destinations for review rather than hiding a possible
        # rename behind Git's configurable similarity threshold.
        flags.update(p for p in current if p not in original and current[p]['kind']!='directory')
    return {'changed_paths':changed,'qualifying':bool(qualifying),'qualifying_paths':qualifying,'flagged_paths':sorted(flags)}


def verification_verdict(*,suites,before,after,all_stopped_normally,qualifying,cancelled):
    if cancelled:return 'cancelled'
    if not qualifying or before!=after:return 'failed'
    if not all_stopped_normally or not suites or any(s.get('verdict')=='incomplete' for s in suites):return 'incomplete'
    return 'passed' if all(s.get('verdict')=='passed' for s in suites) else 'failed'


class VerificationService:
    """Runner decisions over a trusted execution adapter; never runs test code."""
    def __init__(self,ledger,executor,clock=time.time):
        self.ledger=ledger;self.executor=executor;self.clock=clock

    def _record(self,record):
        previous=self.ledger.evidence_history('verification',record['verification_id'])
        if previous and previous[-1]['body']['verdict'] in ('passed','failed','incomplete','cancelled'):
            raise ValueError('terminal verification is immutable; allocate a new verification ID')
        self.ledger.append_evidence('verification',record['verification_id'],record)

    def verify(self,candidate,policy,*,deadline,cancelled=lambda:False,agent_checks=(),on_registered=None):
        config=policy.data
        deadline=min(deadline,self.clock()+config['limits']['stage_timeout'])
        if candidate['repository']!=config['repository']:raise ValueError('candidate policy repository mismatch')
        if candidate['content_hash']!=digest(candidate['manifest']):raise ValueError('candidate manifest hash mismatch')
        change=classify_changes(config,candidate['baseline_manifest'],candidate['manifest'])
        record={'verification_id':str(uuid.uuid4()),'attempt_id':candidate['attempt_id'],
                'candidate_sha':candidate['candidate_sha'],'tree_id':candidate['tree_id'],
                'content_hash':candidate['content_hash'],'content_manifest':candidate['manifest'],'policy_hash':policy.policy_hash,
                'target_kind':config['target_kind'],'repository':config['repository'],
                'suites':[],'execution_job_ids':[],'stopped_proofs':[],
                'source_before':candidate['content_hash'],'source_after':candidate['content_hash'],
                'flagged_paths':change['flagged_paths'],'qualifying':change['qualifying'],
                'agent_reported_checks':list(agent_checks),'verdict':'pending','failure_reason':None}
        self._record(record)
        record['verdict']='running';self._record(record)
        normal=True
        for suite in config['suites']:
            if cancelled() or self.clock()>=deadline:break
            try:
                kwargs={'deadline':min(deadline,self.clock()+suite['timeout'])}
                if on_registered is not None:kwargs['on_registered']=on_registered
                receipt=self.executor.execute_verification(candidate,suite,config['limits'],**kwargs)
                required={'execution','stopped_proof','argv','cwd','started_at','ended_at','exit_code','signal','timeout',
                          'report','output_hash','log_id','source_before','source_after','image','environment'}
                _keys(receipt,required)
                ref=validate_execution('execution_reference',receipt['execution'])
                if ref['job_id'] in record['execution_job_ids']:raise ValueError('verification job reused')
                record['execution_job_ids'].append(ref['job_id'])
                proof=validate_execution('stopped_proof',receipt['stopped_proof'])
                if (ref['stage']!='verification' or ref['attempt_id']!=candidate['attempt_id'] or
                    proof.get('backend')!='docker-v1' or proof.get('execution')!=ref or
                    receipt['argv']!=suite['argv'] or receipt['cwd']!=suite['cwd'] or receipt['image']!=suite['image']):
                    raise ValueError('suite execution/policy identity mismatch')
                if (type(receipt['timeout'])!=bool or receipt['exit_code']!=proof['inspection']['exit_code'] or
                    receipt['signal'] is not None and (type(receipt['signal'])!=int or not 1<=receipt['signal']<=64)):
                    raise ValueError('suite exit/timeout evidence mismatch')
                record['stopped_proofs'].append(proof)
                normal=normal and proof['evidence_path']=='normal' and not proof['inspection']['oom_killed']
                if (type(receipt['started_at']) not in (int,float) or type(receipt['ended_at']) not in (int,float) or
                    not math.isfinite(receipt['started_at']) or not math.isfinite(receipt['ended_at']) or
                    receipt['ended_at']<receipt['started_at'] or receipt['ended_at']>deadline or
                    receipt['ended_at']-receipt['started_at']>suite['timeout']):raise ValueError('invalid suite timing')
                if not re.fullmatch(r'[a-f0-9]{64}',receipt['output_hash']) or str(uuid.UUID(receipt['log_id']))!=receipt['log_id']:
                    raise ValueError('bounded private output reference required')
                if not isinstance(receipt['environment'],str) or not 0<len(receipt['environment'])<=256:
                    raise ValueError('bounded execution environment identity required')
                counts=parse_report(suite['adapter'],receipt['report'])
                decision=evaluate_suite(suite,counts,exit_code=receipt['exit_code'] if receipt['signal'] is None else None,timeout=receipt['timeout'])
                public={k:v for k,v in receipt.items() if k not in ('report','execution','stopped_proof')}
                record['suites'].append({**public,'id':suite['id'],'adapter':suite['adapter'],**decision})
                if receipt['source_before']!=candidate['content_hash'] or receipt['source_after']!=candidate['content_hash']:
                    record['source_after']=receipt['source_after'];normal=False
            except Exception as exc:
                record['suites'].append({'id':suite['id'],'verdict':'incomplete','reason':type(exc).__name__+': incomplete trusted suite evidence'})
                record['failure_reason']='Required suite evidence unavailable or invalid.'
                normal=False;break
        complete=len(record['suites'])==len(config['suites'])
        record['verdict']=verification_verdict(suites=record['suites'] if complete else [],before=record['source_before'],
            after=record['source_after'],all_stopped_normally=normal,qualifying=change['qualifying'],cancelled=cancelled())
        if record['verdict']!='passed' and not record['failure_reason']:
            if not change['qualifying']:record['failure_reason']='No qualifying content change against the approved baseline.'
            elif cancelled():record['failure_reason']='Verification cancelled.'
            elif record['source_before']!=record['source_after']:record['failure_reason']='Candidate source changed during verification.'
            elif not complete:record['failure_reason']='Required suites did not finish before the protected deadline.'
            elif not normal:record['failure_reason']='Normal stopped execution proof is missing; abnormal recovery cannot certify success.'
            else:record['failure_reason']='; '.join(s['id']+': '+str(s.get('reason') or s['verdict']) for s in record['suites'] if s['verdict']!='passed')[:4096]
        self._record(record)
        return record

    def require_publishable(self,record,candidate,policy):
        history=self.ledger.evidence_history('verification',record['verification_id'])
        if not history or history[-1]['body']!=record or record['verdict']!='passed':raise ValueError('immutable passing verification required')
        for field in ('attempt_id','candidate_sha','tree_id','content_hash'):
            if record[field]!=candidate[field]:raise ValueError('verified candidate changed')
        if record['policy_hash']!=policy.policy_hash:raise ValueError('verified policy changed')
        return {'verification_id':record['verification_id'],'policy_hash':record['policy_hash'],
                'candidate_sha':record['candidate_sha'],'content_hash':record['content_hash']}


def public_verification(record):
    """Allowlisted public evidence; private logs and arbitrary report text stay private."""
    from .config import diagnostic
    fields=('verification_id','candidate_sha','tree_id','content_hash','policy_hash','target_kind','verdict','failure_reason','flagged_paths')
    result={key:record[key] for key in fields}
    result['suites']=[]
    for suite in record['suites']:
        public={key:suite[key] for key in ('id','argv','cwd','image','environment','adapter','verdict','counts','reason') if key in suite}
        def clean(value):
            if isinstance(value,str):return diagnostic(value)
            if isinstance(value,list):return [clean(x) for x in value]
            if isinstance(value,dict):return {k:clean(v) for k,v in value.items()}
            return value
        result['suites'].append(clean(public))
    return result
