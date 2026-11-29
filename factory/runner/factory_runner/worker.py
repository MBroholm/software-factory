"""One transactional launch claim, fresh immutable context, runner-owned transport."""
import json
from contextlib import contextmanager
from .effects import push_dispatch
from .contracts import canonical
from .results import public_outcome, stuck

class Worker:
    def __init__(self,ledger,github,git,codex,services,secrets=()):
        self.ledger=ledger; self.github=github; self.git=git; self.codex=codex; self.services=services; self.secrets=secrets
    def dispatch(self,id):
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
