"""Untrusted final output; only allowlisted public fields leave the runner."""
import json
from pathlib import Path
from jsonschema import Draft202012Validator
from .config import diagnostic

SCHEMA=json.loads(Path(__file__).with_name('agent-result.json').read_text())

def require_question_content(question):
    if question is not None and any(not question[field].strip() for field in ('text', 'context')):
        raise ValueError('blank question or decision context')

def validate_outcome(value):
    try:
        Draft202012Validator(SCHEMA).validate(value)
        kind=value['outcome']
        if (kind=='question')!=(value['question'] is not None): raise ValueError('question condition')
        if (kind=='stuck')!=(value['stuck_reason'] is not None): raise ValueError('stuck condition')
        require_question_content(value['question'])
    except Exception as exc: raise ValueError('invalid structured agent outcome') from exc
    return value

def stuck(reason):
    return {'outcome':'stuck','summary':'Execution stopped without a reviewable result.','question':None,
      'checks':[],'unchecked_criteria':['Task acceptance remains unchecked.'],'stuck_reason':diagnostic(reason)}

def public_outcome(value,secrets=()):
    validate_outcome(value)
    def clean(v):
        if isinstance(v,str): return diagnostic(v,secrets)
        if isinstance(v,list): return [clean(x) for x in v]
        if isinstance(v,dict): return {k:clean(x) for k,x in v.items()}
        return v
    cleaned = clean(value)
    require_question_content(cleaned['question'])
    return cleaned


def advanced_result(agent,id,candidate,record,pushed,proofs,complete,cancelled,manifest,*,not_dispatched=False,agent_claim=None,source):
    from .verification import public_verification
    reference=None
    if record:
        reference={key:record[key] for key in ('verification_id','policy_hash','candidate_sha','content_hash')}
    return {**agent,'id':id+'-result','attempt':id,'protocol_version':2,'execution_backend':'docker-v1','source':source,
            'candidate':{k:candidate[k] for k in ('candidate_sha','tree_id','content_hash')} if candidate else None,
            'verification':reference,'runner_checks':public_verification(record) if record else None,
            'agent_reported_checks':record['agent_reported_checks'] if record else (agent_claim or agent)['checks'],
            'agent_reported_summary':(agent_claim or agent)['summary'],
            'flagged':bool(record and record['flagged_paths']),'pushed_sha':pushed,
            'stopped_proof':proofs[0] if complete and proofs else None,'stopped_proofs':proofs,
            'not_dispatched':not_dispatched,'cancelled':cancelled,'manifest':manifest,
            'check_provenance':'runner verification; agent-reported checks are separate'}
