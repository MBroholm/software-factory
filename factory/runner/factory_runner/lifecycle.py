"""Bounded advanced service shutdown; durable uncertainty never means stopped."""
import time


def pause(ledger):
    with ledger.tx() as connection:connection.execute('UPDATE control SET paused=1 WHERE id=1')


def inspect(ledger):
    slot=ledger.slot()
    with ledger.connect() as connection:
        paused=bool(connection.execute('SELECT paused FROM control WHERE id=1').fetchone()[0])
    return {'paused':paused,'schema_version':ledger.schema_version(),'slot':slot,
        'attempt':ledger.get(slot['attempt_id']) if slot['attempt_id'] else None}


def shutdown(runner,*,budget=15):
    end=time.monotonic()+min(15,max(0,budget));pause(runner.ledger)
    slot=runner.ledger.slot();id=slot['attempt_id']
    if id:
        attempt=runner.ledger.get(id)
        if not attempt['cancellation']:
            runner.ledger.cancel(id,{'reason':'Container service stopping',
                'closure_reference':'advanced-service-shutdown'})
        try:
            runner.services.deadline=end
            runner.services.stop(id,'cancellation')
            runner.reconciler.reconcile(id)
        except Exception:
            runner.ledger.hold(id,'reconciliation: bounded service shutdown unresolved')
        finally:runner.services.deadline=None
    drained=runner.dispatch.close(timeout=max(0,end-time.monotonic()))
    if id and not drained:runner.ledger.hold(id,'reconciliation: controller shutdown unresolved')
    return inspect(runner.ledger)
