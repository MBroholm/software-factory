"""Reconcile durable ownership against named units; never dispatch replacement work."""
import time
from .results import stuck

class Reconciler:
    def __init__(self,ledger,services,git=None):
        self.ledger=ledger;self.services=services;self.git=git
    def reconcile(self,id=None):
        deadline=time.monotonic()+4
        adapters=[x for x in (self.services,self.git) if x is not None]
        previous=[getattr(x,'deadline',None) for x in adapters]
        try:
            for adapter in adapters:adapter.deadline=deadline
            return self._reconcile(id)
        finally:
            for adapter,value in zip(adapters,previous):adapter.deadline=value
    def _reconcile(self,id=None):
        slot=self.ledger.slot();id=id or slot['attempt_id']
        if not id:return True
        a=self.ledger.get(id)
        if a['status']=='released':return not bool(slot['hold_reason'])
        # A terminal result can acquire a Docker hold during shutdown. Recheck
        # every original job before clearing that hold; keep the result intact.
        if a['result'] and a['result']['stopped_proof'] and not slot['hold_reason']:return True
        if slot['attempt_id']!=id:return False
        if a['result'] and a['result'].get('not_dispatched') and not a['executions']:return not bool(slot['hold_reason'])
        return self._factory(a)

    def _factory(self,a):
        id=a['id']
        try:
            if not hasattr(self.services,'active'):raise RuntimeError('Docker recovery adapter unavailable')
            active=self.services.active(id)
            if a['status']=='reserved' and not a['cancellation']:return True
            if a['status'] in ('reserved','accepted') and not active:
                from .results import build_result
                result=build_result(stuck('Factory attempt ended before dispatch; explicit retry required'),id,None,None,None,[],True,
                    bool(a['cancellation']),None,not_dispatched=True,source=a['payload']['source'])
                self.ledger.finish(id,result,expected_status={'reserved','accepted'})
                return not bool(self.ledger.slot()['hold_reason'])
            observed=self.services.observe(id)
            expired=a['deadline'] is not None and self.ledger.clock()>=a['deadline']-10
            clock_safe=a['started_at'] is None or self.ledger.clock()>=a['started_at']
            if not observed['all_stopped'] and (a['cancellation'] or expired or not clock_safe or not active):
                reason='cancellation' if a['cancellation'] else 'deadline' if expired or not clock_safe else 'owner'
                self.services.stop(id,reason);observed=self.services.observe(id)
            if active and not a['cancellation'] and not expired and clock_safe:return True
            if active:raise RuntimeError('controller cleanup still active')
            if not observed['all_stopped']:raise RuntimeError('all-job Docker termination proof unavailable')
            if a['result']:
                self.ledger.confirm_stopped(id,observed['proofs'])
            else:
                from .results import build_result
                result=build_result(stuck('Factory controller interrupted; explicit retry required'),id,None,None,None,observed['proofs'],True,
                    bool(a['cancellation']),None,source=a['payload']['source'])
                self.ledger.finish(id,result,expected_status={'dispatching','running','awaiting_stop'})
            with self.ledger.tx() as c:
                c.execute("UPDATE reservation SET hold_reason=NULL WHERE attempt_id=? AND (hold_reason LIKE 'Docker reconciliation:%' OR hold_reason IN ('Docker reconciliation required; other backends forbidden','factory execution ownership or stopped proof unknown','dispatch acknowledgement unknown'))",(id,))
            return not bool(self.ledger.slot()['hold_reason'])
        except Exception:
            existing=self.ledger.slot()['hold_reason']
            if not existing or existing.startswith('Docker reconciliation:'):
                self.ledger.hold(id,'Docker reconciliation: exact ownership/termination unresolved')
            return False
