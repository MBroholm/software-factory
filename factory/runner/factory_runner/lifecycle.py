"""Bounded factory service shutdown; durable uncertainty never means stopped."""
import time


def pause(ledger):
    with ledger.tx() as connection:connection.execute('UPDATE control SET paused=1 WHERE id=1')


def inspect(ledger):
    slot=ledger.slot()
    with ledger.connect() as connection:
        paused=bool(connection.execute('SELECT paused FROM control WHERE id=1').fetchone()[0])
    return {'paused':paused,'schema_version':ledger.schema_version(),'slot':slot,
        'attempt':ledger.get(slot['attempt_id']) if slot['attempt_id'] else None}


def _check_completed_stop(attempt, services):
    """A terminal label alone cannot stand in for every registered job's proof."""
    from .contracts import validate_execution
    result=attempt['result'];refs=attempt['executions'];proofs=result['stopped_proofs']
    if not refs:
        if not (result.get('not_dispatched') and not proofs and result['stopped_proof'] is None):
            raise RuntimeError('completed result has no all-job stopped evidence')
        return
    if not proofs or result['stopped_proof']!=proofs[0] or len(proofs)!=len(refs):
        raise RuntimeError('incomplete completed-job proofs')
    by_job={}
    for proof in proofs:
        validate_execution('stopped_proof',proof)
        ref=proof['execution']
        if proof['backend']!='docker-v1' or ref['job_id'] in by_job or ref not in refs:
            raise RuntimeError('foreign or duplicate completed-job proof')
        by_job[ref['job_id']]=proof
    observed=services.observe(attempt['id'])
    if not observed['all_stopped'] or observed['active'] or observed['proofs']!=proofs:
        raise RuntimeError('completed-job stop readback changed or unknown')


def collection_available(ledger,services,request,ready):
    """Drain a stopped owned result while admission stays paused after restart."""
    try:
        effect=request['effect'];slot=ledger.slot()
        if slot['attempt_id']!=effect['attempt_id'] or slot['generation']!=effect['generation'] or slot['hold_reason']:
            return False
        a=ledger.get(slot['attempt_id'])
        if a['status']!='terminal' or not a['result'] or a['cancellation'] or a['result']['cancelled'] or services.active(a['id']):return False
        with ledger.connect() as c:
            if not c.execute('SELECT paused FROM control WHERE id=1').fetchone()[0]:return False
        if not ready():return False
        from time import monotonic
        previous=services.deadline
        try:
            services.deadline=monotonic()+4
            _check_completed_stop(a,services)
        finally:services.deadline=previous
        return True
    except Exception:return False


def shutdown(runner,*,budget=15):
    end=time.monotonic()+min(15,max(0,budget));pause(runner.ledger)
    from .contracts import canonical
    # Serialize task selection and cancellation with completion/release. A result
    # already awaiting collection keeps any existing owner cancellation unchanged.
    with runner.ledger.tx() as c:
        id=c.execute('SELECT attempt_id FROM reservation WHERE id=1').fetchone()[0]
        if id:
            attempt=runner.ledger._get(c,id)
            completed=attempt['status']=='terminal' and attempt['result'] is not None
            if not completed and not attempt['cancellation']:
                c.execute('UPDATE attempts SET cancellation=? WHERE id=?',
                    (canonical({'reason':'Container service stopping',
                     'closure_reference':'factory-service-shutdown'}),id))
    if id:
        try:
            runner.services.deadline=end
            runner.services.stop(id,'owner' if completed else 'cancellation')
            if completed:_check_completed_stop(attempt,runner.services)
            runner.reconciler.reconcile(id)
        except Exception:
            runner.ledger.hold(id,'reconciliation: bounded service shutdown unresolved')
        finally:runner.services.deadline=None
    drained=runner.dispatch.close(timeout=max(0,end-time.monotonic()))
    if id and not drained:runner.ledger.hold(id,'reconciliation: controller shutdown unresolved')
    return inspect(runner.ledger)
