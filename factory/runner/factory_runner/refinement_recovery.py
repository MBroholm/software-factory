"""Owner-verified retirement of one unpublished refinement lease.

Retains the original proof checks; never clears n8n busy, writes GitHub,
replays a workflow or grants task approval.
"""

def recover_refinement_lease(policy, metadata, issue, previous, current, owner_record, apply=False):
    import json
    import subprocess
    import uuid
    from factory_runner.contracts import canonical, digest
    from factory_runner.github_broker import Forbidden

    def require(ok, message):
        if not ok:
            raise Forbidden(message)

    require(isinstance(owner_record, str) and 1 <= len(owner_record.strip()) <= 512,
            'Explicit bounded owner recovery record required')
    require(previous != current and previous.isdigit() and current.isdigit(), 'Distinct exact failed executions required')
    require(not metadata['writers'] and len(metadata['workflows']) == 4 and
            all(not w['active'] and not w['activeVersionId'] for w in metadata['workflows']),
            'Deactivate all four workflows; no active writers permitted')
    require({str(e['id']): e['status'] for e in metadata['failed']} == {previous: 'error', current: 'error'},
            'Both exact executions must have failed')
    rows = metadata['rows']
    require(len(rows) == 1 and rows[0]['key'] == 'global' and rows[0]['busy'] == 1 and
            rows[0]['execution_id'] == current and rows[0]['issue_number'] == issue,
            'Retain the current held n8n row until lease recovery finishes')
    slot = policy.ledger.slot()
    require(not slot['attempt_id'] and not slot['hold_reason'], 'Empty unheld coding slot required')
    key = policy.repository + ':' + str(issue)
    old_id, current_id = 'refine:' + previous, 'refine:' + current
    lease = policy._latest('broker_guard_lease', key)
    require(lease == {'owner': old_id, 'state': 'active'}, 'Exact unresolved previous lease required')
    guard = policy._latest('broker_guard', old_id)
    require(guard and guard['kind'] == 'refine' and not policy._latest('broker_guard', current_id),
            'Only the previous execution may own a refinement plan')
    with policy.transport.bounded(__import__('time').monotonic() + 8):
        snapshot = policy._snapshot(issue)
    require(not any(c.get('body', '').startswith('<!-- factory:') for c in snapshot['comments']),
            'Unpublished first refinement only; published history requires separate reconciliation')
    request = {'contract_version': 2, 'request_id': str(uuid.uuid4()), 'repository': policy.repository,
               'operation': 'add_state', 'arguments': {'issue_number': issue, 'from_state': 'Ideas', 'to_state': 'Refining'},
               'effect': {'guard_execution_id': current_id, 'source_digest': guard['source_digest']}}
    data = {'owner_id': policy.owner_id, 'repository': policy.repository, 'request': request,
            'snapshot': snapshot, 'attempt': None, 'effect_kind': None, 'guard': None, 'tracked_attempt': None}
    from factory_runner.contracts import MAX_BODY
    raw = canonical(data).encode()
    require(len(raw) <= MAX_BODY, 'Bounded source required')
    result = subprocess.run([policy.node, str(policy.script)], input=raw, capture_output=True, timeout=3,
                            env={'PATH': '/usr/local/bin:/usr/bin:/bin', 'HOME': '/nonexistent', 'LANG': 'C.UTF-8'})
    require(result.returncode == 0 and len(result.stdout) <= MAX_BODY and
            json.loads(result.stdout).get('allowed') is True, 'Issue must be Ideas with unchanged independently verified source')
    with policy.ledger.tx() as c:
        require(policy._latest('broker_guard_lease', key) == lease, 'Lease changed during recovery')
        slot = dict(c.execute('SELECT * FROM reservation WHERE id=1').fetchone())
        require(not slot['attempt_id'] and not slot['hold_reason'], 'Coding slot changed during recovery')
        latest = {}
        for row in c.execute("SELECT identity,body FROM advanced_events WHERE kind='broker_request' ORDER BY sequence"):
            latest[row['identity']] = json.loads(row['body'])
        relevant = [r for r in latest.values() if (r.get('effect') or {}).get('guard_execution_id') in (old_id, current_id)]
        require(relevant and all(r['state'] in ('confirmed', 'definitive_failure') for r in relevant),
                'Unknown or pending broker effects require exact reconciliation')
        confirmed = [r for r in relevant if r['state'] == 'confirmed']
        require(len(confirmed) == 2 and {r['operation'] for r in confirmed} == {'add_state', 'remove_state'} and
                all(r['effect']['guard_execution_id'] == old_id for r in confirmed),
                'Only the previous confirmed entry label pair may have occurred')
        for receipt in confirmed:
            row = c.execute("SELECT body FROM advanced_events WHERE kind='broker_intent' AND identity=? ORDER BY sequence DESC LIMIT 1",
                            (receipt['request_id'],)).fetchone()
            intent = json.loads(row[0])['request'] if row else None
            require(intent and digest(intent) == receipt['request_hash'] and
                    intent['arguments'] == {'issue_number': issue, 'from_state': 'Ideas', 'to_state': 'Refining'},
                    'Exact confirmed entry intents required')
        proof = {'previous_execution': previous, 'failed_execution': current, 'issue_number': issue,
                 'owner_record': owner_record.strip(), 'source_digest': guard['source_digest'],
                 'confirmed_requests': sorted(r['request_id'] for r in confirmed), 'snapshot_sha256': digest(snapshot)}
        if apply:
            policy._event(c, 'broker_guard_recovery', key, proof)
            policy._event(c, 'broker_guard', old_id, {'kind': 'retired', 'source_digest': guard['source_digest'], 'recovery': proof})
            policy._event(c, 'broker_guard_lease', key, {'owner': old_id, 'state': 'abandoned'})
    return {'verified': True, 'lease_retired': bool(apply), 'issue_number': issue,
            'n8n_guard_changed': False, 'github_write_attempted': False, 'workflow_replayed': False}
