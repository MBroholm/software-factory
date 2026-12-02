"""Reconstruct test counts from bounded reports, never from arbitrary stdout."""
import json
import xml.etree.ElementTree as ET

MAX_REPORT=1024*1024


def _counts(events):
    if not isinstance(events,list) or len(events)>100000:raise ValueError('bounded test events required')
    ids=[];skips=[];counts={'passed':0,'failed':0,'errored':0,'skipped':0}
    for event in events:
        if not isinstance(event,dict) or set(event)!= {'id','outcome'}:raise ValueError('invalid test event')
        identity=event['id'];outcome=event['outcome']
        if not isinstance(identity,str) or not identity or len(identity)>1024 or identity in ids or outcome not in counts:
            raise ValueError('duplicate/invalid stable test event')
        ids.append(identity);counts[outcome]+=1
        if outcome=='skipped':skips.append(identity)
    executed=counts['passed']+counts['failed']+counts['errored']
    return {'discovered':len(ids),'executed':executed,**counts,'test_ids':ids,'skipped_test_ids':skips}


def parse_report(adapter,raw):
    if not isinstance(raw,bytes) or len(raw)>MAX_REPORT:raise ValueError('bounded machine report required')
    if adapter=='unittest-json':
        def unique(pairs):
            value={}
            for key,item in pairs:
                if key in value:raise ValueError('duplicate report key')
                value[key]=item
            return value
        value=json.loads(raw,object_pairs_hook=unique)
        if not isinstance(value,dict) or set(value)!= {'version','events'} or type(value['version'])!=int or value['version']!=1:
            raise ValueError('unsupported machine report')
        return _counts(value['events'])
    if adapter=='junit-xml':
        if b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper():raise ValueError('XML declarations forbidden')
        root=ET.fromstring(raw)
        if root.tag not in ('testsuites','testsuite'):raise ValueError('JUnit suite required')
        events=[]
        for test in root.iter('testcase'):
            name=test.get('name');classname=test.get('classname')
            if not name or not classname:raise ValueError('stable JUnit classname/name required')
            outcomes=[child.tag for child in test if child.tag in ('failure','error','skipped')]
            if len(outcomes)>1:raise ValueError('ambiguous JUnit outcome')
            outcome={'failure':'failed','error':'errored','skipped':'skipped'}.get(outcomes[0] if outcomes else None,'passed')
            events.append({'id':classname+'.'+name,'outcome':outcome})
        return _counts(events)
    raise ValueError('unsupported report adapter')
