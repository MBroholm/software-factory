"""Record saved workflow IDs after runtime readiness checks; no source comparison."""
import re

KINDS=('refine','reserve','collect','track')
NAMES={kind:'Factory '+kind.title() for kind in KINDS}


def control_table(settings, deployment):
    value=settings.get('FACTORY_CONTROL_TABLE_ID','')
    if not re.fullmatch(r'[A-Za-z0-9]{1,128}',value):
        raise ValueError('Save the control table ID in the owner environment first')
    if deployment.get('control_table_id') not in (None,value):
        raise ValueError('Saved control table differs from the deployment binding')
    return value


def workflow_binding(deployment, table_id, saved):
    """Check readiness and IDs without inspecting workflow contents or Git."""
    table=saved.get('table')
    if not table or table.get('id')!=table_id or not table.get('projectId'):
        raise ValueError('Owner control table/project required')
    rows=saved.get('rows',[])
    if saved.get('writers') or len(rows)!=1 or rows[0].get('key')!='global' or rows[0].get('busy')!=0 or not all(isinstance(rows[0].get(k),str) for k in ('execution_id','started_at')):
        raise ValueError('No active executions and one free typed global guard required')
    workflows=saved.get('workflows',[])
    if len(workflows)!=4:
        raise ValueError('Exactly four owner-imported workflows required')
    ids={}
    for kind in KINDS:
        matches=[w for w in workflows if w.get('name')==NAMES[kind]]
        if len(matches)!=1:raise ValueError('Unique matching workflow required: '+kind)
        actual=matches[0]
        if actual.get('active') or actual.get('activeVersionId') or not isinstance(actual.get('id'),str) or not actual['id']:
            raise ValueError('Inactive unpublished workflow required: '+kind)
        ids[kind]=actual['id']
    if len(set(ids.values()))!=4:raise ValueError('Distinct workflow IDs required')
    if deployment.get('workflow_ids') not in (None,ids):raise ValueError('Saved workflow IDs differ from deployment binding')
    if deployment.get('project_id') not in (None,table['projectId']):raise ValueError('Saved project differs from deployment binding')
    return {'control_table_id':table_id,'workflow_ids':ids,'project_id':table['projectId']}
