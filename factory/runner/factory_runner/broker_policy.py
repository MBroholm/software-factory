"""Independent broker source/effect authorization using fixed trusted planners.

Only credential-free JSON reaches Node. HTTP callers cannot choose policy code,
executables, credential paths or upstream hosts. Every write rereads GitHub.
"""
import copy
import json
from pathlib import Path
import re
import subprocess
import time
from types import SimpleNamespace
from urllib.parse import parse_qs,urlsplit
from .contracts import canonical,digest,MAX_BODY
from .github import GitHub
from .github_broker import Forbidden,STATES,sanitize
from .ledger import Conflict,Missing


class BrokerPolicy:
    def __init__(self,ledger,repository,owner_id,transport,*,script='/opt/factory/scripts/broker-policy.cjs',node='/usr/local/bin/node'):
        self.ledger=ledger;self.repository=repository;self.owner_id=owner_id;self.transport=transport
        self.script=Path(script);self.node=node
        if not self.script.is_absolute() or any(p.is_symlink() for p in (self.script,*self.script.parents)):raise ValueError('fixed real policy artifact required')
        binary=Path(node)
        if not binary.is_absolute() or binary.name!='node' or binary.is_symlink():raise ValueError('reviewed absolute Node executable required')

    def _latest(self,kind,id):
        history=self.ledger.evidence_history(kind,id);return history[-1]['body'] if history else None

    def _event(self,c,kind,id,body):
        encoded=canonical(body)
        if len(encoded.encode())>MAX_BODY:raise Forbidden('bounded broker policy evidence required')
        c.execute('INSERT INTO advanced_events(kind,identity,body,recorded_at) VALUES(?,?,?,?)',(kind,id,encoded,self.ledger.clock()))

    def _read(self,path):
        status,value=self.transport.request('GET',path)
        if status!=200:raise Forbidden('independent GitHub evidence unavailable')
        # Independent reads use the same closed evidence fields as broker reads.
        # GitHub's unrelated URLs/repository metadata must not consume the policy
        # budget, while source bodies and authority/merge fields remain bounded.
        return sanitize(value)

    def _pages(self,path):
        values=[]
        for page in range(1,101):
            batch=self._read(path+('&' if '?' in path else '?')+f'per_page=100&page={page}')
            if not isinstance(batch,list) or len(batch)>100:raise Forbidden('bounded complete source pages required')
            values.extend(batch)
            if len(canonical(values).encode())>MAX_BODY:raise Forbidden('source evidence exceeds policy budget')
            if len(batch)<100:
                ids=[v['id'] for v in values]
                if len(ids)!=len(set(ids)):raise Forbidden('duplicate source page identities')
                return values
        raise Forbidden('incomplete source evidence')

    def _snapshot(self,number):
        issue=self._read(f'issues/{number}')
        if not isinstance(issue,dict) or issue.get('number')!=number or issue.get('user',{}).get('id')!=self.owner_id or issue.get('pull_request'):
            raise Forbidden('configured owner issue required')
        comments=self._pages(f'issues/{number}/comments');events=self._pages(f'issues/{number}/events')
        pulls=self._pages('pulls?state=all')
        for i,pull in enumerate(pulls):
            if pull.get('head',{}).get('repo',{}).get('full_name')==self.repository and pull.get('head',{}).get('ref')=='issue-'+str(number):
                pulls[i]=self._read('pulls/'+str(pull['number']))
        return {'issue':issue,'comments':comments,'events':events,'pulls':pulls}

    def _verifier(self,snapshot,*,require_marker=True,approved_events=None):
        number=snapshot['issue']['number']
        def read(path):
            parsed=urlsplit(path);base=f'issues/{number}'
            if parsed.path==base:
                issue=copy.deepcopy(snapshot['issue']);issue['labels']=[{'name':'Building'}];return issue
            kind=parsed.path.removeprefix(base+'/')
            if kind not in ('comments','events'):raise Forbidden('closed independent source route required')
            values=snapshot[kind]
            if kind=='events' and approved_events is not None:
                values=[v for v in values if v.get('label',{}).get('name')!='Approved']+approved_events
            page=int(parse_qs(parsed.query)['page'][0]);return values[(page-1)*100:page*100]
        github=GitHub(SimpleNamespace(repository=self.repository,owner_id=self.owner_id),read=read)
        github.deadline=time.monotonic()+2
        return github

    def _attempt(self,request):
        effect=request['effect'];a=self.ledger.get(effect['attempt_id'])
        if (a['payload'].get('contract_version')!=2 or a['payload']['repository']!=self.repository or a['issue_number']!=request['arguments']['issue_number'] or
            a['payload']['source']['source_digest']!=effect['source_digest']):raise Forbidden('exact factory attempt/source required')
        if a['status']=='released':
            if (a['release_evidence'] or {}).get('generation')!=effect['generation']:raise Forbidden('released generation mismatch')
        else:
            slot=self.ledger.slot()
            if slot['attempt_id']!=a['id'] or slot['generation']!=effect['generation'] or slot['hold_reason']:raise Forbidden('current unheld task generation required')
        return a

    def authorize_terminal_tracking(self,request):
        return self(request,terminal_only=True)

    def _refinement_failure_ready(self,request):
        """Only a current lease with confirmed prior effects may finish failure."""
        effect=request['effect'];owner=effect['guard_execution_id']
        lease=self._latest('broker_guard_lease',self.repository+':'+str(request['arguments']['issue_number']))
        if not lease or lease.get('state')!='active' or lease.get('owner')!=owner:
            raise Forbidden('active refinement ownership required')
        with self.ledger.tx() as c:
            rows=c.execute("SELECT body FROM advanced_events WHERE kind='broker_intent' ORDER BY sequence").fetchall()
        prior=[]
        for row in rows:
            old=json.loads(row[0])['request']
            if old['request_id']==request['request_id'] or old['effect'].get('guard_execution_id')!=owner:continue
            receipt=self._latest('broker_request',old['request_id'])
            if not receipt or receipt.get('state')!='confirmed':raise Forbidden('unresolved refinement effect; retain ownership')
            op=old['operation'];args=old['arguments']
            entry=op in ('add_state','remove_state') and args.get('to_state')=='Refining'
            failure=op=='post_comment' and args.get('purpose')=='failure' or op in ('add_state','remove_state') and args.get('to_state')=='Ideas'
            if not (entry or failure):raise Forbidden('refinement publication already started')
            prior.append(old)
        if not all(any(v['operation']==op and v['arguments'].get('to_state')=='Refining' for v in prior) for op in ('add_state','remove_state')):
            raise Forbidden('confirmed Refining entry required')

    def __call__(self,request,*,terminal_only=False):
        op=request['operation'];x=request['arguments'];effect=request['effect'];a=None;kind=None;guard=None
        if 'attempt_id' in effect:a=self._attempt(request)
        else:
            guard=self._latest('broker_guard',effect['guard_execution_id'])
            if effect['guard_execution_id'].startswith('refine:') and (x.get('purpose')=='failure' or x.get('to_state')=='Ideas'):
                self._refinement_failure_ready(request)
        with self.transport.bounded(time.monotonic()+8):snapshot=self._snapshot(x['issue_number'])
        if a:
            if op in ('resume_answer','complete_answer'):kind='answer'
            elif op=='post_comment':kind='attempt' if x['purpose']=='attempt' else 'comment'
            elif op=='create_pr':kind='pr'
            elif op=='add_flagged':kind='flagged'
            elif op in ('add_state','remove_state'):
                kind='scope_refinement' if a['status']=='released' and x['to_state']=='Ideas' else 'building' if x['to_state']=='Building' else 'closure_state' if a['cancellation'] and any(e['kind']=='closure_state' for e in a['effects']) else 'state'
            if kind!='answer':
                e=next((e for e in a['effects'] if e['kind']==kind),None)
                expected={'body':x['body']} if op=='post_comment' else {k:x[k] for k in ('body','head','base','title')} if op=='create_pr' else {'state':x['to_state']} if op in ('add_state','remove_state') else None
                if not e or e['status']!='pending' or e['intent_hash']!=digest(e['content']) or expected is not None and e['content']!=expected:
                    raise Forbidden('exact pending durable effect required')
                if kind in ('pr','flagged') or kind=='state' and x.get('to_state')=='Your QA':
                    from .effects import require_verification
                    with self.ledger.tx() as c:require_verification(c,a,(a['result'] or {}).get('pushed_sha'))
            if kind not in ('answer','scope_refinement') and x.get('to_state')!='Done':
                github=self._verifier(snapshot)
                if kind=='building':
                    virtual=copy.deepcopy(snapshot);virtual['issue']['labels']=[{'name':'Approved'}]
                    # Snapshot data only; preserve actual approval events.
                    github=self._verifier(virtual)
                    original=github.read
                    def approved_read(path):
                        value=original(path)
                        if path==f"issues/{a['issue_number']}":value['labels']=[{'name':'Approved'}]
                        return value
                    github.read=approved_read;github.verify(a['payload'],building=False)
                else:
                    options={}
                    if (kind=='state' and x.get('to_state')=='Waiting for you' and a['status']=='terminal'
                        and (a['result'] or {}).get('outcome')=='question'):
                        from .questions import question_body
                        options['published_question']=question_body(a)
                    github.verify(a['payload'],building=True,require_marker=kind!='attempt',**options)
            if op=='complete_answer':
                with self.ledger.connect() as c:
                    rows=c.execute("SELECT identity,body FROM advanced_events WHERE kind='broker_request' AND json_extract(body,'$.operation')='resume_answer' AND json_extract(body,'$.state')='confirmed'").fetchall()
                matches=[(row['identity'],json.loads(row['body'])) for row in rows if json.loads(row['body'])['effect']==effect]
                if len(matches)!=1:raise Forbidden('exact confirmed answer-derived approval required')
                authorization=self._latest('broker_authorization',matches[0][0])
                old=authorization['approved_events'];current=[v for v in snapshot['events'] if v.get('label',{}).get('name')=='Approved']
                from .github import timestamp
                if (current and timestamp(current[-1]['created_at'])<=timestamp(a['question']['claim']['continuation']['answer']['created_at'])):raise Forbidden('derived approval predates exact owner answer')
                if current[:len(old)]!=old or len(current)!=len(old)+1 or current[-1].get('event')!='labeled' or current[-1].get('actor',{}).get('id')!=self.owner_id:
                    raise Forbidden('derived approval lineage changed')
        tracked=None
        for comment in sorted(snapshot['comments'],key=lambda c:c['id'],reverse=True):
            match=re.match(r'^<!-- factory:attempt:v[23] (\{[^\n]+\}) -->',comment['body'])
            if match:
                try:tracked=self.ledger.get(json.loads(match[1])['attempt'])
                except Missing:pass
                break
        if terminal_only:
            if (op not in ('add_state','remove_state') or x.get('from_state')!='Your QA' or x.get('to_state')!='Done' or
                not effect.get('guard_execution_id','').startswith('track:') or not tracked or
                tracked['payload'].get('contract_version')!=2 or tracked['status']!='released' or
                (tracked.get('release_evidence') or {}).get('publication',{}).get('state')!='Your QA'):
                raise Forbidden('released factory QA tracking required')
            from .effects import require_verification
            with self.ledger.tx() as c:require_verification(c,tracked,(tracked.get('result') or {}).get('pushed_sha'))
        # Attempt-scoped publication already carries the complete attempt.
        # Tracking needs its own record only for guard-scoped requests.
        data={'owner_id':self.owner_id,'repository':self.repository,'request':request,'snapshot':snapshot,'attempt':a,
              'effect_kind':kind,'guard':guard,'tracked_attempt':tracked if a is None else None}
        raw=canonical(data).encode()
        if len(raw)>MAX_BODY:raise Forbidden('bounded independent policy snapshot required')
        result=subprocess.run([self.node,str(self.script)],input=raw,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
            env={'PATH':'/usr/local/bin:/usr/bin:/bin','HOME':'/nonexistent','LANG':'C.UTF-8'},timeout=3,check=False)
        if result.returncode or len(result.stdout)>MAX_BODY:raise Forbidden('independent planner refused operation')
        plan=json.loads(result.stdout)
        if plan.get('allowed') is not True:raise Forbidden('independent policy denied operation')
        authorization={'effect_kind':kind,'guard':plan.get('guard'),'finish':plan.get('finish') is True,
            'approved_events':[v for v in snapshot['events'] if v.get('label',{}).get('name')=='Approved']}
        with self.ledger.tx() as c:
            if a:
                current=self.ledger._get(c,a['id'])
                if current['payload_hash']!=a['payload_hash'] or current['cancellation']!=a['cancellation']:raise Forbidden('attempt changed during source verification')
            if plan.get('guard'):
                id=effect['guard_execution_id'];lease_key=self.repository+':'+str(x['issue_number'])
                row=c.execute("SELECT body FROM advanced_events WHERE kind='broker_guard_lease' AND identity=? ORDER BY sequence DESC LIMIT 1",(lease_key,)).fetchone()
                lease=json.loads(row[0]) if row else None
                if lease and lease['state']=='active' and lease['owner']!=id:raise Forbidden('another unresolved broker guard owns issue')
                if guard is None:self._event(c,'broker_guard',id,plan['guard'])
                self._event(c,'broker_guard_lease',lease_key,{'owner':id,'state':'active'})
            self._event(c,'broker_authorization',request['request_id'],authorization)
        return True

    def confirmed(self,request,receipt):
        authorization=self._latest('broker_authorization',request['request_id'])
        if not authorization or not authorization['finish'] or 'guard_execution_id' not in request['effect']:return
        id=request['effect']['guard_execution_id'];key=self.repository+':'+str(request['arguments']['issue_number'])
        with self.ledger.tx() as c:
            row=c.execute("SELECT body FROM advanced_events WHERE kind='broker_guard_lease' AND identity=? ORDER BY sequence DESC LIMIT 1",(key,)).fetchone()
            lease=json.loads(row[0]) if row else None
            if not lease or lease['owner']!=id:raise Conflict('broker guard lease changed')
            if lease['state']=='active':self._event(c,'broker_guard_lease',key,{'owner':id,'state':'completed'})
