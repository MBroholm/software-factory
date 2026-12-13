"""Owner-verified Stuck recovery; exact no-create and unissued-publication checks.

These are the existing narrow recovery validators and publisher, packaged with
trusted runner code. No auto-selection, launch retry or uncertain-write replay.
"""

def failure_plan(policy, snapshot, attempt):
    import json
    import subprocess
    from factory_runner.contracts import canonical, MAX_BODY
    names = ('refinement-runtime', 'reservation-runtime', 'attempt-protocol',
             'collection-runtime', 'question-runtime', 'tracking-runtime', 'publication-runtime')
    source = '\n'.join((policy.script.parent/(name+'.cjs')).read_text().split('module.exports =')[0] for name in names)
    source = source.replace('const OWNER_ID = 202449424;', 'const OWNER_ID = '+json.dumps(policy.owner_id)+';')
    source = source.replace("const REPOSITORY = 'MBroholm/software-factory';", 'const REPOSITORY = '+json.dumps(policy.repository)+';')
    program = "const fs=require('fs'),vm=require('vm');const d=JSON.parse(fs.readFileSync(0,'utf8'));process.stdout.write(vm.runInNewContext(d.source+'\\nJSON.stringify(factoryCollectionPlan(s.issue,s.comments,s.pulls,a))',{s:d.snapshot,a:d.attempt},{timeout:1000}));"
    raw = canonical({'source': source, 'snapshot': snapshot, 'attempt': attempt}).encode()
    if len(raw) > MAX_BODY:
        raise ValueError('Bounded recovery plan required')
    r = subprocess.run([policy.node, '-e', program], input=raw, capture_output=True, timeout=3,
                       env={'PATH': '/usr/local/bin:/usr/bin:/bin', 'HOME': '/nonexistent', 'LANG': 'C.UTF-8'})
    if r.returncode or len(r.stdout) > MAX_BODY:
        raise ValueError('Trusted failure planner refused recovery')
    plan = json.loads(r.stdout)
    if plan['action'] != 'post_failure' or plan['target'] != 'Stuck':
        raise ValueError('Only a new Stuck publication is permitted')
    return plan


def publish_failure(ledger, policy, broker, a, slot, plan):
    import uuid
    from factory_runner.ledger import Conflict
    def require(ok,message):
        if not ok:raise Conflict(message)
    attempt_id=a['id']
    effect = {'attempt_id': attempt_id, 'generation': slot['generation'], 'source_digest': a['payload']['source']['source_digest']}
    def dispatch(operation, arguments):
        request = {'contract_version':2,'request_id':str(uuid.uuid4()),'repository':policy.repository,
                   'operation':operation,'arguments':arguments,'effect':effect}
        receipt = broker.execute(request, role='orchestrator')
        require(receipt['state'] == 'confirmed', 'Publication unconfirmed; preserve reservation and reconcile original request')
        return receipt['data']
    ledger.effect(attempt_id, 'comment', {'phase':'intent','content':{'body':plan['body']},'external':None})
    comment = dispatch('post_comment', {'issue_number':a['issue_number'],'purpose':'failure','body':plan['body']})
    require(comment.get('body') == plan['body'] and comment.get('user',{}).get('id') == policy.owner_id, 'Exact failure comment receipt required')
    ledger.effect(attempt_id, 'comment', {'phase':'confirmed','content':{'body':plan['body']},'external':{'comment_id':comment['id']}})
    ledger.effect(attempt_id, 'state', {'phase':'intent','content':{'state':'Stuck'},'external':None})
    arguments = {'issue_number':a['issue_number'],'from_state':'Building','to_state':'Stuck'}
    dispatch('add_state', arguments)
    labels = dispatch('remove_state', arguments)
    require('Stuck' in [l['name'] for l in labels] and 'Building' not in [l['name'] for l in labels], 'Stuck transition unconfirmed')
    ledger.effect(attempt_id, 'state', {'phase':'confirmed','content':{'state':'Stuck'},'external':{'issue_number':a['issue_number'],'state':'Stuck'}})
    ledger.release(attempt_id, {'generation':slot['generation'],'stopped_proof':a['result']['stopped_proof'],'stopped_proofs':a['result']['stopped_proofs'],'publication':{'state':'Stuck'}})
    return {'failure_comment_id':comment['id'],'slot_released':True}


def recover_not_started(ledger, client, policy, broker, metadata, attempt_id, owner_record, apply=False):
    import copy
    import json
    import math
    import time
    import uuid
    from factory_runner.contracts import canonical, digest, validate, validate_execution
    from factory_runner.ledger import Conflict
    from factory_runner.ownership import unresolved_broker

    def require(ok, message):
        if not ok:
            raise Conflict(message)

    require(isinstance(owner_record, str) and 1 <= len(owner_record.strip()) <= 512, 'Explicit owner recovery record required')
    require(not metadata['writers'] and len(metadata['workflows']) == 4 and
            all(not w['active'] and not w['activeVersionId'] for w in metadata['workflows']),
            'Four inactive unpublished workflows and no writers required')
    rows = metadata['rows']
    require(len(rows) == 1 and rows[0]['key'] == 'global' and rows[0]['busy'] == 0, 'Free n8n control row required')
    with ledger.connect() as c:
        require(c.execute('SELECT paused FROM control WHERE id=1').fetchone()[0] == 1, 'Paused runner required')
        require(not unresolved_broker(c), 'Unknown broker effects require exact reconciliation')
    a = ledger.get(attempt_id)
    slot = ledger.slot()
    require(slot['attempt_id'] == attempt_id and slot['generation'] >= 1 and
            slot['hold_reason'] == 'factory execution ownership or stopped proof unknown', 'Exact prelaunch recovery hold required')
    require(a['payload'].get('contract_version') == 2 and a['status'] == 'awaiting_stop' and
            a['phase'] == 'awaiting_stop' and not a['cancellation'] and not a['verification'], 'Failed factory prelaunch attempt required')
    r = a['result']
    require(r and r['outcome'] == 'stuck' and not any(r[k] for k in
            ('candidate', 'verification', 'pushed_sha', 'manifest', 'stopped_proof', 'stopped_proofs')) and
            not r['not_dispatched'] and not a['payload'].get('manifest'), 'No candidate, dispatch result, partial work or push permitted')
    require(len(a['executions']) == 1, 'Exactly one unused agent registration required')
    ref = a['executions'][0]
    validate_execution('execution_reference', ref)
    require(ref['stage'] == 'agent' and ref['attempt_id'] == attempt_id and ref['generation'] == slot['generation'], 'Exact agent registration required')
    require({e['kind'] for e in a['effects']} == {'building', 'attempt'} and
            all(e['status'] == 'confirmed' for e in a['effects']), 'Only confirmed Building and attempt-marker effects permitted')
    inventory = client.recovery()
    require(inventory.get('inventory_verified') is True and inventory.get('quiescent') is True and
            inventory.get('deployment_id') == ref['deployment_id'], 'Fresh quiescent executor inventory required')
    job = client._call('GET', '/v1/jobs/'+ref['job_id'], None, client.clock()+5)
    proof = job.get('not_started_proof')
    require(job.get('execution') == ref and job.get('state') == 'not_started' and not job.get('container_id'),
            'Executor must prove immutable not_started state with no container')
    require(isinstance(proof, dict) and set(proof) == {'kind','execution','daemon_id','daemon_session','registration_hash','observed_containers','checked_at'}, 'Exact not-started proof required')
    require(proof['kind'] == 'container-create-not-issued' and proof['execution'] == ref and
            proof['observed_containers'] == [] and proof['daemon_id'] == inventory['daemon_id'] and
            proof['daemon_session'] == inventory['daemon_session'] and
            isinstance(proof['registration_hash'], str) and len(proof['registration_hash']) == 64 and
            all(c in '0123456789abcdef' for c in proof['registration_hash']) and
            type(proof['checked_at']) in (int,float) and math.isfinite(proof['checked_at']) and
            0 < proof['checked_at'] <= client.clock(), 'Exact current-daemon no-create proof required')
    with policy.transport.bounded(time.monotonic()+8):
        snapshot = policy._snapshot(a['issue_number'])
    require(snapshot['issue']['state'] == 'open' and
            [l['name'] for l in snapshot['issue']['labels'] if l['name'] in ('Ideas','Refining','Ready for approval','Approved','Building','Your QA','Done','Waiting for you','Stuck')] == ['Building'],
            'Unchanged Building issue required')
    policy._verifier(snapshot).verify(a['payload'], building=True)
    recovered = {**r, 'not_dispatched': True}
    validate('result_v2', recovered)
    preview = copy.deepcopy(a)
    preview.update(status='terminal', phase='terminal', executions=[], result=recovered)
    plan = failure_plan(policy, snapshot, preview)
    report = {'verified': True, 'applied': False, 'attempt': attempt_id, 'issue_number': a['issue_number'],
              'target': 'Stuck', 'original_history_preserved': True, 'coding_retried': False, 'approval_granted': False}
    if not apply:
        return report
    # No current execution is discarded: a registered identifier whose create was
    # never issued is archived with its immutable executor proof. Earlier phase
    # records remain unchanged; only the active-registration projection is empty.
    with ledger.tx() as c:
        current = ledger._get(c, attempt_id)
        owned = ledger._owned(c, attempt_id)
        require(current == a and dict(owned) == slot and
                c.execute('SELECT paused FROM control WHERE id=1').fetchone()[0] == 1 and
                not unresolved_broker(c), 'Attempt, pause or effects changed during recovery')
        policy._event(c, 'not_started_recovery', attempt_id,
                      {'owner_record': owner_record.strip(), 'registered_execution': ref,
                       'not_started_proof': proof, 'inventory': inventory,
                       'previous_result': r, 'previous_result_hash': digest(r)})
        ledger._phase(c, attempt_id, 'terminal', [], None)
        c.execute("UPDATE attempts SET result=?,status='terminal',stopped_at=? WHERE id=?",
                  (canonical(recovered), ledger.clock(), attempt_id))
        c.execute('UPDATE reservation SET hold_reason=NULL WHERE attempt_id=?', (attempt_id,))
    publication=publish_failure(ledger,policy,broker,a,slot,plan)
    return {**report,'applied':True,**publication,'runner_paused':True}


def recover_failure_publication(ledger,client,policy,broker,metadata,attempt_id,execution_id,owner_record,apply=False):
    import copy
    import time
    from factory_runner.contracts import digest
    from factory_runner.ledger import Conflict
    from factory_runner.ownership import unresolved_broker

    def require(ok,message):
        if not ok:raise Conflict(message)

    require(isinstance(owner_record,str) and 1<=len(owner_record.strip())<=512,'Explicit owner publication review required')
    require(not metadata['writers'] and len(metadata['workflows'])==4,'Four workflows and no active writers required')
    inactive=all(not w['active'] and not w['activeVersionId'] for w in metadata['workflows'])
    if apply:require(inactive,'Deactivate/unpublish all workflows before apply')
    require(str(metadata['failed']['id'])==execution_id and metadata['failed']['status']=='error' and
            isinstance(metadata.get('collect_workflow_id'),str) and
            metadata['failed'].get('workflowId')==metadata['collect_workflow_id'],'Exact failed Collect execution required')
    a=ledger.get(attempt_id);slot=ledger.slot()
    require(a['payload'].get('contract_version')==2 and a['status']=='terminal' and a['result'] and
            a['result']['outcome']=='stuck' and not a['cancellation'] and not a['result']['pushed_sha'] and
            slot['attempt_id']==attempt_id and not slot['hold_reason'],'Owned unheld terminal failure required')
    rows=metadata['rows']
    require(len(rows)==1 and rows[0]['key']=='global' and rows[0]['busy']==0,
            'Free refinement guard required for owner maintenance')
    pending=[e for e in a['effects'] if e['status']!='confirmed']
    require(len(pending)==1 and pending[0]['kind']=='comment' and pending[0]['status']=='pending' and
            {e['kind'] for e in a['effects']}=={'building','attempt','comment'},'Only one pending failure comment is recoverable')
    with ledger.connect() as c:
        require(not unresolved_broker(c),'Uncertain broker effects require exact receipt reconciliation')
        requests=c.execute("SELECT body FROM advanced_events WHERE kind='broker_intent'").fetchall()
        for row in requests:
            request=__import__('json').loads(row[0])['request']
            require(not ((request.get('effect') or {}).get('attempt_id')==attempt_id and
                         request['operation']=='post_comment' and request['arguments'].get('purpose')=='failure'),
                    'A failure broker intent already exists; reconcile the original request instead')
    inventory=client.recovery()
    require(inventory.get('inventory_verified') is True and inventory.get('quiescent') is True,'Fresh quiescent executor inventory required')
    proofs={p['execution']['job_id']:p for p in a['result']['stopped_proofs']}
    require(a['executions'] and len(proofs)==len(a['executions']),'Complete registered stopped proofs required')
    for ref in a['executions']:
        job=client.status(ref,deadline=a['deadline'])
        require(job.get('execution')==ref and job.get('state')=='stopped' and
                job.get('stopped_proof')==proofs.get(ref['job_id']) and not job.get('output_hold') and
                (job.get('result') or {}).get('output_artifact_id'),'Exact stopped job and retained output required')
    with policy.transport.bounded(time.monotonic()+8):snapshot=policy._snapshot(a['issue_number'])
    require([l['name'] for l in snapshot['issue']['labels'] if l['name'] in ('Ideas','Refining','Ready for approval','Approved','Building','Your QA','Done','Waiting for you','Stuck')]==['Building'],
            'Building issue required')
    policy._verifier(snapshot).verify(a['payload'],building=True)
    clean=copy.deepcopy(a);clean['effects']=[e for e in a['effects'] if e['kind']!='comment']
    plan=failure_plan(policy,snapshot,clean)
    require(pending[0]['content']=={'body':plan['body']},'Existing pending body differs from trusted failure plan')
    report={'verified':True,'applied':False,'workflows_inactive':inactive,'attempt':attempt_id,
            'issue_number':a['issue_number'],'target':'Stuck','coding_retried':False,'approval_granted':False}
    if not apply:return report
    with ledger.tx() as c:
        require(ledger._get(c,attempt_id)==a and dict(ledger._owned(c,attempt_id))==slot and
                not unresolved_broker(c),'Attempt or ownership changed during recovery')
        policy._event(c,'owner_unissued_failure_publication',attempt_id,
                      {'execution_id':execution_id,'owner_record':owner_record.strip(),'pending_body_hash':digest(plan['body']),
                       'result_hash':digest(a['result']),'inventory':inventory,'no_prior_broker_intent':True})
    return {**report,'applied':True,**publish_failure(ledger,policy,broker,a,slot,plan)}
