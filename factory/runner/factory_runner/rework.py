"""Owner-approved issue feedback, tied to a safely published predecessor."""
import re
from datetime import datetime
from .contracts import digest


def timestamp(value):
    return datetime.fromisoformat(value.replace('Z', '+00:00')).timestamp()


def feedback(comments, owner, start, end):
    found = []
    for c in comments:
        if c.get('user', {}).get('id') != owner or re.match(r'^(?:<!--\s*)?factory:', c['body'].lstrip()):
            continue
        if start < timestamp(c['created_at']) < end:
            if timestamp(c['updated_at']) >= end:
                raise ValueError('review feedback edited after approval')
            found.append({k: c[k] for k in ('id', 'body', 'created_at', 'updated_at')} | {'body_sha256': digest(c['body'])})
    found.sort(key=lambda c: c['id'])
    if not found or len(found) > 20 or len({c['id'] for c in found}) != len(found):
        raise ValueError('one to twenty exact owner review comments required')
    return found


def verify_feedback(payload, comments, events, owner):
    review = payload['review']
    approvals = [e for e in events if e['id'] == review['approval_event_id']]
    if len(approvals) != 1 or approvals[0].get('actor', {}).get('id') != owner or approvals[0].get('label', {}).get('name') != 'Approved' or approvals[0]['event'] != 'labeled' or approvals[0]['created_at'] != review['approved_at']:
        raise ValueError('review approval changed')
    previous = sorted((e for e in events if e['id'] < review['approval_event_id'] and e['event'] == 'labeled' and e.get('label', {}).get('name') in ('Ideas','Refining','Ready for approval','Approved','Building','Your QA','Done','Waiting for you','Stuck')), key=lambda e: e['id'])
    if not previous or previous[-1]['id'] != review['qa_event_id'] or previous[-1]['label']['name'] != 'Your QA' or previous[-1].get('actor', {}).get('id') != owner or previous[-1]['created_at'] != review['qa_entered_at']:
        raise ValueError('review must return directly from Your QA')
    if feedback(comments, owner, timestamp(review['qa_entered_at']), timestamp(review['approved_at'])) != review['feedback']:
        raise ValueError('review feedback edited, missing or ambiguous')


def require_predecessor(previous, payload):
    """Ledger facts cannot be replaced by workflow-provided review metadata."""
    r = previous['result']; review = payload['review']
    effects = {e['kind']: e for e in previous['effects']}
    if previous['status'] != 'released' or previous['cancellation'] or r['outcome'] != 'done' or not r['stopped_proof'] or not r.get('verification') or any(e['status'] != 'confirmed' for e in previous['effects']):
        raise ValueError('review predecessor is not safely released success')
    if effects.get('state', {}).get('external') != {'state':'Your QA','issue_number':previous['issue_number']}:
        raise ValueError('review predecessor QA unconfirmed')
    pr = effects.get('pr', {})
    if pr.get('external') != {'number':review['pr_number'],'sha':review['head_sha']} or pr.get('content', {}).get('body') != review['pr_body'] or pr['content']['title'] != review['pr_title'] or r['pushed_sha'] != review['head_sha'] or r['manifest']['head_sha'] != review['head_sha']:
        raise ValueError('review PR/head differs from confirmed predecessor')
    for key in ('repository','issue_number','owner_author_id','branch','base_sha','source','specification'):
        if payload[key] != previous['payload'][key]:
            raise ValueError('review changes frozen task identity')
    if payload['manifest'] != r['manifest'] or payload['authorization']['initial_approval_event'] != previous['payload']['authorization']['initial_approval_event']:
        raise ValueError('review work provenance changed')

    previous_auth=previous['payload']['authorization']
    if not previous_auth.get('approval_event',previous_auth['initial_approval_event']) < review['qa_event_id'] < review['approval_event_id']:
        raise ValueError('review needs a new QA entry and approval')
    expected=list(previous['payload']['discussion'])
    ids={c['id'] for c in expected}
    for c in review['feedback']:
        if c['id'] not in ids:expected.append({k:c[k] for k in ('id','body','body_sha256')})
    history=previous['payload'].get('history',[])+([previous['payload']['continuation']] if 'continuation' in previous['payload'] else [])
    if payload['discussion']!=expected or payload.get('history',[])!=history:
        raise ValueError('review discussion/history changed')
