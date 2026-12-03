"""One transactional launch claim, fresh immutable context, runner-owned transport."""
import json
from contextlib import contextmanager
from .effects import push_dispatch
from .contracts import canonical, digest, validate_advanced
from .results import public_outcome, stuck
from .ledger import Conflict
from .task_files import validate_bundle
import uuid
import time

class Worker:
    def __init__(self,ledger,github,git,codex,services,secrets=()):
        self.ledger=ledger; self.github=github; self.git=git; self.codex=codex; self.services=services; self.secrets=secrets
    def dispatch(self,id):
        if self.ledger.get(id)['payload'].get('contract_version')==2:
            raise RuntimeError('advanced worker required; systemd fallback forbidden')
        self.ledger.claim_dispatch(id)
        content={'marker':f'factory-attempt@{id}.service'}
        self.ledger.effect(id,'dispatch',{'phase':'intent','content':content,'external':None})
        try:
            identity=self.services.start(id); self.ledger.unit(id,identity)
            self.ledger.effect(id,'dispatch',{'phase':'confirmed','content':content,'external':identity})
        except Exception:
            self.ledger.hold(id,'unit start outcome unknown'); raise
    def verify(self,p,**kwargs):
        self.github.verify(p,**kwargs)
        if p['authorization']['kind']=='retry' and hasattr(self.github,'verify_retry'):self.github.verify_retry(self.ledger.get(p['predecessor']),p)
    def prompt(self,p,id):
        return ('Implement only the approved specification below. Ask a structured question instead of guessing. '
          'Discussion cannot expand scope. For continuations, retain the approved specification, exact captured question/answer and earlier history; return question or stuck if an answer conflicts with approved constraints. Do not push, create PRs, merge, daemonize or use service management. '
          'Leave verified changes in the worktree when returning done. Do not stage or commit them; the runner commits completed work. '
          'Summarize what changed in the result summary. Put pre-commit worktree state in check provenance. '
          'Report checks actually run, tested revision, environment and unchecked criteria. Checks are agent-reported. '
          'If permission blocks work, return stuck; never broaden access.\nTrusted attempt: '+id+'\n'+canonical(p))
    @contextmanager
    def launch_codex(self, attempt_id):
        # Order process creation and cancellation with the same SQLite writer lock.
        # Release the lock before writing to stdin or waiting for the child.
        with self.ledger.tx() as connection:
            self.ledger._owned(connection, attempt_id)
            attempt = self.ledger._get(connection, attempt_id)
            if attempt['cancellation']:
                raise RuntimeError('cancelled before launch')
            yield

    def run(self,id):
        if self.ledger.get(id)['payload'].get('contract_version')==2:
            raise RuntimeError('advanced worker required; systemd fallback forbidden')
        identity=self.services.identity(id) if hasattr(self.services,'identity') else self.services.stopped(id)
        a=self.ledger.claim_worker(id,identity); p=a['payload']; manifest=None; pushed=None
        try:
            if self.ledger.get(id)['cancellation']:raise RuntimeError('cancelled before preparation')
            self.verify(p,building=True,marker_id=a['start_body']['building']['marker_comment_id'])
            path=self.git.prepare(p,id)
            # Revalidate after potentially slow preparation and immediately before model spawn.
            self.verify(p,building=True,marker_id=a['start_body']['building']['marker_comment_id'])
            if self.ledger.get(id)['cancellation']: raise RuntimeError('cancelled before launch')
            result=public_outcome(self.codex.run(
                self.prompt(p,id), path, id, lambda: self.launch_codex(id),
            ),self.secrets)
            manifest=self.git.snapshot(p,id)
            if result['outcome']=='done':
                self.verify(p,building=True,marker_id=a['start_body']['building']['marker_comment_id'])
                if self.ledger.get(id)['cancellation']: raise RuntimeError('cancelled before push')
                self.git.commit_result(p,manifest)
                manifest=self.git.snapshot(p,id)
                self.git.validate_push_candidate(p,manifest)
                content={'sha':manifest['head_sha'],'head':p['branch'],'base':'main'}
                self.ledger.effect(id,'push',{'phase':'intent','content':content,'external':None})
                try:
                    pushed=self.git.push(p,id,manifest,lambda: push_dispatch(self.ledger,id,content))
                    if pushed is not None:
                        self.ledger.effect(id,'push',{'phase':'confirmed','content':content,'external':{'sha':pushed}})
                except Exception:
                    self.ledger.effect(id,'push',{'phase':'unknown','content':content,'external':None})
                    raise
                if pushed is None:
                    raise RuntimeError('cancelled before push dispatch')
        except Exception as exc:
            result=public_outcome(stuck(type(exc).__name__+': '+str(exc)),self.secrets)
            try: manifest=self.git.snapshot(p,id)
            except Exception: pass
        try:proof=self.services.stopped(id)
        except Exception:
            self.ledger.hold(id,'stopped process evidence unknown')
            proof={}
        result={**result,'id':id+'-result','attempt':id,'pushed_sha':pushed,
                'stopped_proof':proof if proof.get('cgroup_empty') else None,
                'cancelled':bool(self.ledger.get(id)['cancellation']),'diagnostics':[],
                'manifest':manifest,'check_provenance':'agent-reported; not independently verified'}
        self.ledger.finish(id,result,manifest)


class AdvancedWorker:
    """Advanced orchestration over explicit executor/candidate/transport adapters.

    The API/controller must schedule run separately after the quick dispatch
    claim. There is no systemd fallback and no task-code subprocess on the runner.
    """
    def __init__(self,ledger,github,candidates,execution,verification,policy,transport,secrets=()):
        self.ledger=ledger;self.github=github;self.candidates=candidates;self.execution=execution
        self.verification=verification;self.policy=policy;self.transport=transport;self.secrets=secrets

    def dispatch(self,id):
        if self.ledger.get(id)['payload'].get('contract_version')!=2:raise Conflict('advanced protocol required')
        self.ledger.claim_dispatch(id)

    def _fresh(self,a):
        current=self.ledger.get(a['id'])
        if current['cancellation']:raise RuntimeError('cancelled before next stage')
        if self.ledger.clock()>=a['deadline']-10:raise TimeoutError('useful execution deadline exhausted')
        previous=getattr(self.github,'deadline',None)
        self.github.deadline=time.monotonic()+min(8,a['deadline']-10-self.ledger.clock())
        try:
            self.github.verify(a['payload'],building=True,marker_id=a['start_body']['building']['marker_comment_id'])
            if a['payload']['authorization']['kind']=='retry' and hasattr(self.github,'verify_retry'):
                self.github.verify_retry(self.ledger.get(a['payload']['predecessor']),a['payload'])
        finally:self.github.deadline=previous

    @contextmanager
    def _push_guard(self,a,candidate,record,content):
        # Git performs its slow remote/content reads before entering this guard.
        # Recheck live approval/source last, then serialize cancellation + spawn.
        self.verification.require_publishable(record,candidate,self.policy)
        self._fresh(a)
        with push_dispatch(self.ledger,a['id'],content) as allowed:yield allowed

    def run(self,id):
        a=self.ledger.claim_advanced_worker(id);p=a['payload'];candidate=None;record=None
        self.candidates.deadline=time.monotonic()+max(0,a['deadline']-10-self.ledger.clock())
        result=stuck('Advanced work did not complete.');agent_claim=None;pushed=None;proofs=[];attempted_execution=False
        cancelled=lambda:bool(self.ledger.get(id)['cancellation'])
        def register(ref):
            phase='agent_running' if ref['stage']=='agent' else 'verifying'
            self.ledger.phase(id,phase,execution=ref)
        try:
            self._fresh(a)
            if self.policy is None:raise ValueError('protected verification policy missing')
            if hasattr(self.transport,'fetch_base'):
                self.transport.fetch_base(p,self.candidates)
                self._fresh(a) # Source/approval can change during network reads.
            baseline_id=f"{p['repository']}:{p['issue_number']}:{p['authorization']['initial_approval_event']}"
            baseline=self.ledger.advanced_history('baseline',baseline_id)
            if baseline:
                original=baseline[0]['body']
                if original['base_sha']!=p['base_sha']:raise Conflict('original approved baseline changed')
            else:
                original={'base_sha':p['base_sha'],'manifest':self.candidates.manifest(p['base_sha'])}
                self.ledger.append_advanced('baseline',baseline_id,original)
            input_sha=p['manifest']['head_sha'] if p.get('manifest') else p['base_sha']
            expected_partial=p['manifest']['status_hash'] if p.get('manifest') else None
            input_bundle,input_receipt=self.candidates.export(input_sha)
            if p.get('manifest') and digest(input_receipt['manifest'])!=expected_partial:
                raise Conflict('retained partial-work fingerprint changed')
            self._fresh(a);attempted_execution=True
            packet=self.execution.run_agent(p,id,deadline=a['deadline']-10,on_registered=register,
                cancelled=cancelled,input_bundle=input_bundle,input_receipt=input_receipt)
            expected={'result','execution','stopped_proof','artifact_id','snapshot_hash','receipt','bundle'}
            if not isinstance(packet,dict) or set(packet)!=expected:raise ValueError('incomplete stopped agent output')
            ref=validate_advanced('execution_reference',packet['execution'])
            proof=validate_advanced('stopped_proof',packet['stopped_proof'])
            if (ref['stage']!='agent' or ref['attempt_id']!=id or proof.get('execution')!=ref or
                ref not in self.ledger.get(id)['executions']):raise ValueError('stopped agent identity mismatch')
            proofs.append(proof)
            if str(uuid.UUID(packet['artifact_id']))!=packet['artifact_id'] or len(packet['snapshot_hash'])!=64:
                raise ValueError('accepted immutable output identity required')
            validate_bundle(packet['bundle'],packet['receipt'])
            self.ledger.phase(id,'agent_stopped')
            result=public_outcome(packet['result'],self.secrets)
            agent_claim=result
            candidate=self.candidates.candidate(p['base_sha'],packet['bundle'],packet['receipt'],
                attempt=id,repository=p['repository'],issue=p['issue_number'],predecessor=p['predecessor'])
            candidate.update(baseline_manifest=original['manifest'],
                imported_partial_work_fingerprint=digest(input_receipt['manifest']) if p['predecessor'] else None,
                source_artifact_id=packet['artifact_id'],snapshot_hash=packet['snapshot_hash'],stopped_agent_proof=proof)
            self.ledger.append_advanced('candidate',id,candidate)
            if (proof.get('evidence_path')!='normal' or proof['inspection']['exit_code']!=0 or proof['inspection']['oom_killed']):
                raise RuntimeError('abnormal or unsuccessful agent termination cannot certify done')
            if result['outcome']=='done':
                self._fresh(a);self.ledger.phase(id,'done_claim');self.ledger.phase(id,'candidate_ready')
                record=self.verification.verify(candidate,self.policy,deadline=a['deadline']-10,
                    cancelled=cancelled,agent_checks=result['checks'],on_registered=register)
                proofs.extend(record['stopped_proofs'])
                if record['verdict']!='passed':raise RuntimeError(record['failure_reason'])
                reference=self.verification.require_publishable(record,candidate,self.policy)
                self.ledger.phase(id,'verified',verification=reference)
                self._fresh(a);self.candidates.require_exact(candidate)
                content={'sha':candidate['candidate_sha'],'head':p['branch'],'base':'main'}
                self.ledger.effect(id,'push',{'phase':'intent','content':content,'external':None})
                self.verification.require_publishable(record,candidate,self.policy)
                self.ledger.phase(id,'pushing')
                try:
                    self.transport.deadline=time.monotonic()+max(0,a['deadline']-10-self.ledger.clock())
                    pushed=self.transport.push_candidate(p,candidate,lambda:self._push_guard(a,candidate,record,content))
                    if pushed is not None:
                        if pushed!=candidate['candidate_sha']:raise ValueError('push acknowledgement candidate mismatch')
                        self.ledger.effect(id,'push',{'phase':'confirmed','content':content,'external':{'sha':pushed}})
                except Exception:
                    self.ledger.effect(id,'push',{'phase':'unknown','content':content,'external':None});raise
                if pushed is None:raise RuntimeError('cancelled before push dispatch')
        except Exception as exc:
            result=public_outcome(stuck(type(exc).__name__+': '+str(exc)),self.secrets)
        if hasattr(self.execution,'stopped_for'):proofs.extend(self.execution.stopped_for(id))
        unique={}
        for proof in proofs:
            key=proof['execution']['job_id']
            if key in unique and unique[key]!=proof:self.ledger.hold(id,'conflicting execution stopped evidence')
            unique[key]=proof
        proofs=list(unique.values())
        refs=self.ledger.get(id)['executions']
        stopped={proof['execution']['job_id']:proof for proof in proofs if proof.get('backend')=='docker-v1'}
        complete=all(ref['job_id'] in stopped and stopped[ref['job_id']]['execution']==ref for ref in refs)
        if (attempted_execution and not refs) or not complete:
            self.ledger.hold(id,'advanced execution ownership or stopped proof unknown')
            complete=False
        if not complete and result['outcome']=='done':result=stuck('All registered execution stopped proofs are required; ownership retained.')
        if result['outcome'] in ('stuck','question'):self.ledger.phase(id,result['outcome'])
        manifest=None
        if candidate:
            manifest={'task':{'repository':p['repository'],'issue_number':p['issue_number']},'predecessor':p['predecessor'],
                'branch':p['branch'],'base_sha':p['base_sha'],'head_sha':candidate['candidate_sha'],
                'status_hash':candidate['content_hash'],'patch_hash':digest(candidate['manifest']),'artifacts':[]}
        from .results import advanced_result
        result=advanced_result(result,id,candidate,record,pushed,proofs,complete,cancelled(),manifest,
                               not_dispatched=not attempted_execution,agent_claim=agent_claim,source=p['source'])
        self.ledger.phase(id,'terminal' if complete else 'awaiting_stop')
        self.ledger.finish(id,result,manifest)


class AdvancedRunner:
    """Production adapter graph; trusted GitHub/transport custody is injected.

    Construction never launches work. Deployment preflight must explicitly
    supply readiness; systemd/Codex host execution are not in this graph.
    """
    def __init__(self,config,*,github=None,transport=None,ready=None,client=None,candidates=None,submit=None,broker=None,policy_script=None):
        from .ledger import Ledger
        from .ownership import DeploymentOwnership
        if config.paths['ledger'].exists():
            from .state_validation import validate_database
            validate_database(config.paths['ledger'])
        self.config=config;self.ledger=Ledger(config.paths['ledger']);self.deployment_ownership=None
        if getattr(config,'ownership_file',None) is not None:
            self.deployment_ownership=DeploymentOwnership(config)
            from .state_fence import attach
            try:attach(self.ledger,config,bootstrap=True)
            except Exception:
                self.deployment_ownership.close();raise
        try:self._initialize(config,github=github,transport=transport,ready=ready,client=client,candidates=candidates,submit=submit,broker=broker,policy_script=policy_script)
        except Exception:
            if self.deployment_ownership:self.deployment_ownership.close()
            raise

    def _initialize(self,config,*,github,transport,ready,client,candidates,submit,broker,policy_script):
        from .config import secret
        from .ledger import Ledger
        from .verification import Policy,VerificationService
        from .executor_client import ExecutorClient,StageExecution
        from .codex import DockerCodex
        from .git import CandidateRepository
        from .services import DockerServices,AdvancedDispatch
        from .reconciler import Reconciler
        from .api import create_app
        policy=Policy.load(config.paths['policy'],expected_hash=config.policy_hash,repository=config.repository,
            target_kind=config.target_kind,task_root=config.paths['work'])
        self.candidates=candidates or CandidateRepository(config.paths['candidates'])
        self.client=client or ExecutorClient(config.executor_url,secret(config.credentials['executor_bearer']),clock=self.ledger.clock)
        stages=StageExecution(self.client,self.ledger,self.candidates,policy,config.deployment_id)
        self.execution=DockerCodex(stages)
        self.verification=VerificationService(self.ledger,self.execution,clock=self.ledger.clock)
        credential_values={role:secret(path) for role,path in config.credentials.items()}
        if len(set(credential_values.values()))!=4:raise ValueError('distinct runner credential roles required')
        secrets=tuple(credential_values.values())
        production=github is None and transport is None
        if github is None:
            from .github import ScopedGitHub
            from .github_broker import GitHubTransport
            from types import SimpleNamespace
            rest=GitHubTransport(config.repository,config.credentials['github_orchestrator'])
            github=ScopedGitHub(SimpleNamespace(repository=config.repository,owner_id=config.owner_id),rest)
        if transport is None:
            from .git import ScopedGitTransport
            transport=ScopedGitTransport(config)
        self.worker=AdvancedWorker(self.ledger,github,self.candidates,self.execution,self.verification,policy,transport,secrets)
        self.dispatch=AdvancedDispatch(self.worker,submit=submit)
        self.services=DockerServices(self.ledger,self.client,active=self.dispatch.active)
        self.reconciler=Reconciler(self.ledger,self.services)
        if ready is None:
            from .config import advanced_preflight
            ready=lambda:advanced_preflight(config,self.ledger,self.client,allow_occupied=True)['ok']
        def available():
            if self.deployment_ownership is not None and not self.deployment_ownership.valid():return False
            with self.ledger.connect() as connection:paused=bool(connection.execute('SELECT paused FROM control WHERE id=1').fetchone()[0])
            return bool(not paused and ready is not None and ready())
        def terminal_available():
            # Terminal tracking does not launch code or need fresh executor probes.
            # Preserve ownership, an empty slot and reconciliation of write effects.
            if self.deployment_ownership is None or not self.deployment_ownership.valid():return False
            from .ownership import accepted_deployment,unresolved_broker
            if not accepted_deployment(self.ledger,config):return False
            with self.ledger.connect() as connection:
                paused=connection.execute('SELECT paused FROM control WHERE id=1').fetchone()[0]
                active=connection.execute("SELECT 1 FROM attempts WHERE status!='released' LIMIT 1").fetchone()
                unresolved=unresolved_broker(connection,excluding=self.ledger.broker_readiness_context.get())
            slot=self.ledger.slot()
            return bool(paused and not active and slot['attempt_id'] is None and not slot['hold_reason'] and not unresolved)
        if production and broker is None:
            from .github_broker import Broker
            from .broker_policy import BrokerPolicy
            policy_options={} if policy_script is None else {'script':policy_script}
            authorizer=BrokerPolicy(self.ledger,config.repository,config.owner_id,rest,**policy_options)
            from .github import ScopedGitHub
            class Answers:
                def verify_answer(self,a,claim):return ScopedGitHub(github.config,rest).verify_answer(a,claim)
            broker=Broker(self.ledger,config.repository,config.owner_id,rest,authorize=authorizer,write_ready=available,github=Answers(),terminal_ready=terminal_available)
        self.broker=broker
        import fcntl,os,stat
        lock_path=str(config.paths['ledger'])+'.controller.lock'
        fd=os.open(lock_path,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
        try:
            mode=os.fstat(fd)
            if not stat.S_ISREG(mode.st_mode) or mode.st_uid!=os.getuid() or mode.st_mode&0o077:raise Conflict('private controller lock required')
            try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:raise Conflict('advanced controller already owns this ledger') from None
            with self.ledger.tx() as connection:connection.execute('UPDATE control SET paused=1 WHERE id=1')
            self.app=create_app(self.ledger,credential_values['orchestrator_bearer'],config.repository,config.owner_id,
                {policy.policy_hash},self.dispatch.dispatch,available,self.reconciler.reconcile,github=github,advanced=True,broker=self.broker)
        except Exception:
            os.close(fd);self.dispatch.close();raise
        self.controller_fd=fd

    def close(self,timeout=10):
        import os
        drained=self.dispatch.close(timeout=timeout)
        # A live controller retains its exclusive lock until process exit.
        if drained and self.controller_fd is not None:os.close(self.controller_fd);self.controller_fd=None
        if drained and self.deployment_ownership:self.deployment_ownership.close()
