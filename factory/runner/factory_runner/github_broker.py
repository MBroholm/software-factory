"""Closed GitHub operation kernel and immutable dispatch receipts.

Transport and source/effect authorization are trusted injected components. No
API is enabled by importing this module; writes default to denied until the
complete factory controller supplies its independently checked policy.
"""
import json
import threading
import time
from collections import OrderedDict
from contextlib import contextmanager
import re
import uuid
from urllib.parse import quote
from .contracts import canonical,digest,MAX_BODY
from .ledger import Conflict,Missing


class Forbidden(Exception):pass

STATES={'Ideas','Refining','Ready for approval','Approved','Building','Your QA','Done','Waiting for you','Stuck'}
TRANSITIONS={('Ready for approval','Refining'),('Waiting for you','Ideas'),('Stuck','Done'),('Waiting for you','Done'),('Approved','Done'),('Ideas','Done'),('Refining','Done'),('Ready for approval','Done'),('Ideas','Refining'),('Refining','Ready for approval'),('Refining','Stuck'),('Refining','Waiting for you'),
             ('Waiting for you','Ideas'),('Approved','Building'),('Building','Your QA'),('Building','Stuck'),
             ('Building','Waiting for you'),('Building','Done'),('Your QA','Done')}
READS={'list_repository_events','list_issues','get_issue','list_comments','get_comment','list_events','list_pulls','get_pull','get_commit','get_ref'}
WRITES={'post_comment','add_state','remove_state','add_flagged','create_pr','resume_answer','complete_answer'}
FIELDS={'issue','id','number','title','body','state','user','actor','labels','label','event','created_at','updated_at','closed_at',
        'pull_request','head','base','ref','sha','object','repo','full_name','name','merged','merged_at','merge_commit_sha',
        'html_url','commit','tree','parents','author','committer','message','login','type','draft'}


def exact(value,keys):
    if not isinstance(value,dict) or set(value)!=set(keys):raise ValueError('exact typed operation fields required')


def identity(value):
    try:
        if not isinstance(value,str) or str(uuid.UUID(value))!=value:raise ValueError()
    except (ValueError,TypeError,AttributeError):raise ValueError('canonical operation UUID required') from None
    return value


def positive(value,maximum=2**53-1):
    if type(value)!=int or not 0<value<=maximum:raise ValueError('bounded positive integer required')
    return value


def text(value,limit):
    if not isinstance(value,str) or not value or len(value.encode())>limit or '\0' in value:raise ValueError('bounded operation text required')
    return value


def sanitize(value,depth=0):
    if depth>20:raise ValueError('response nesting ceiling')
    if isinstance(value,dict):
        result={}
        for k,v in value.items():
            if k not in FIELDS:continue
            if k=='issue':
                if not isinstance(v,dict):raise ValueError('typed event issue identity required')
                result[k]={'number':positive(v.get('number'))}
            else:result[k]=sanitize(v,depth+1)
        return result
    if isinstance(value,list):
        if len(value)>100:raise ValueError('response page ceiling')
        return [sanitize(v,depth+1) for v in value]
    if value is None or type(value) in (str,int,float,bool):return value
    raise ValueError('invalid upstream value')


# Routine observations are not durable effects. Bound both age and encoded size;
# retries can use the same observation briefly, then safely perform a fresh GET.
READ_TTL_SECONDS = 300
READ_CACHE_BYTES = 8 * 1024 * 1024
READ_CACHE_ENTRIES = 256


class Broker:
    def __init__(self,ledger,repository,owner_id,transport,*,authorize=None,write_ready=None,github=None,terminal_ready=None,collection_ready=None):
        if not isinstance(repository,str) or not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',repository):raise ValueError('fixed repository required')
        positive(owner_id)
        self.ledger=ledger;self.repository=repository;self.owner_id=owner_id;self.transport=transport
        self.authorize=authorize;self.write_ready=write_ready;self.github=github;self.terminal_ready=terminal_ready;self.collection_ready=collection_ready
        self._reads = OrderedDict()
        self._read_bytes = 0
        self._read_lock = threading.RLock()

    def _cached_read(self, id):
        now = time.monotonic()
        while self._reads and next(iter(self._reads.values()))[0] <= now:
            _, (_, encoded) = self._reads.popitem(last=False)
            self._read_bytes -= len(encoded)
        entry = self._reads.get(id)
        return json.loads(entry[1]) if entry else None

    def _read(self, request, method, path, body, page):
        # Serializing reads also gives concurrent duplicate GETs one observation.
        # No write authorization or external effect is ever served by this cache.
        with self._read_lock:
            id = request['request_id']
            previous = self._cached_read(id)
            if previous is None:
                # Preserve exact receipts from packages deployed before read
                # retention changed, and reject collisions with durable writes.
                with self.ledger.connect() as c:
                    row = c.execute("SELECT body FROM advanced_events WHERE kind='broker_request' AND identity=? ORDER BY sequence DESC LIMIT 1", (id,)).fetchone()
                previous = json.loads(row[0]) if row else None
            if previous is not None:
                if previous['request_hash'] != digest(request):
                    raise Conflict('immutable broker request conflict')
                return {**previous, 'state': 'unknown'} if previous['state'] == 'intent' else previous
            receipt = {'request_id': id, 'request_hash': digest(request),
                'operation': request['operation'], 'role': 'orchestrator',
                'repository': self.repository, 'effect': None,
                'intended_effect_hash': digest({'method': method, 'path': path, 'body': body}),
                'state': 'intent', 'upstream_status': None, 'data': None,
                'pagination': None, 'recorded_at': self.ledger.clock()}
            try:
                status, data = self._request(method, path, body)
                result = self._outcome(request, receipt, status, data, page)
                if result['state'] != 'confirmed':result['failure_code']='http_status'
            except Exception as error:
                # Closed categories only: exception text can contain private data.
                code = ('timeout' if isinstance(error, TimeoutError) else
                        'connection' if isinstance(error, OSError) else
                        'invalid_response' if isinstance(error, (ValueError, UnicodeError)) else 'unavailable')
                result = {**receipt, 'state': 'unknown', 'failure_code': code}
            result['completed_at'] = self.ledger.clock()
            encoded = canonical(result).encode()
            while self._reads and (self._read_bytes + len(encoded) > READ_CACHE_BYTES or len(self._reads) >= READ_CACHE_ENTRIES):
                _, (_, old) = self._reads.popitem(last=False)
                self._read_bytes -= len(old)
            if len(encoded) <= READ_CACHE_BYTES:
                self._reads[id] = (time.monotonic() + READ_TTL_SECONDS, encoded)
                self._read_bytes += len(encoded)
            return result

    def completed_collection_available(self,request):
        """Admission pause may drain only an already stopped owned result."""
        args=request.get('arguments',{});effect=request.get('effect') or {};op=request.get('operation')
        shape=(op=='create_pr' or op=='add_flagged' or
            op=='post_comment' and args.get('purpose') in ('result','question','failure') or
            op in ('add_state','remove_state') and args.get('from_state')=='Building' and args.get('to_state') in ('Your QA','Waiting for you','Stuck'))
        return bool(shape and 'attempt_id' in effect and self.collection_ready is not None and self.collection_ready(request))

    def terminal_tracking_available(self,request):
        """Only a merged QA label transition may bypass task admission readiness.

        This shape check grants no write authority. The independent policy must
        still prove a released verified factory attempt and its merged PR.
        """
        if not isinstance(request,dict):return False
        args=request.get('arguments');effect=request.get('effect')
        if not isinstance(args,dict) or not isinstance(effect,dict):return False
        return bool(request.get('operation') in ('add_state','remove_state') and
            args.get('from_state')=='Your QA' and args.get('to_state')=='Done' and
            isinstance(effect.get('guard_execution_id'),str) and effect['guard_execution_id'].startswith('track:') and
            self.terminal_ready is not None and self.terminal_ready() and
            hasattr(self.authorize,'authorize_terminal_tracking'))

    def plan(self,request,role):
        if role!='orchestrator':raise Forbidden('orchestrator role required')
        exact(request,('contract_version','request_id','operation','repository','arguments','effect'))
        if type(request['contract_version'])!=int or request['contract_version']!=2:raise ValueError('factory broker protocol required')
        identity(request['request_id'])
        if len(canonical(request).encode())>MAX_BODY-4096:raise ValueError('broker request ceiling')
        if request['repository']!=self.repository:raise Forbidden('repository not allowed')
        op=request['operation'];args=request['arguments'];effect=request['effect'];pagination=None
        if not isinstance(op,str) or op not in READS|WRITES:raise Forbidden('operation not allowed')
        if op in READS and effect is not None:raise ValueError('read has no effect context')
        if op in WRITES:
            if not isinstance(effect,dict) or set(effect) not in ({'guard_execution_id','source_digest'},{'attempt_id','generation','source_digest'}):
                raise Forbidden('scoped effect context required')
            if 'attempt_id' in effect:identity(effect['attempt_id']);positive(effect['generation'])
            else:
                if not isinstance(effect['guard_execution_id'],str) or not re.fullmatch('[A-Za-z0-9_.:-]{1,160}',effect['guard_execution_id']):raise ValueError('bounded guard reference required')
            if not isinstance(effect['source_digest'],str) or not re.fullmatch('[a-f0-9]{64}',effect['source_digest']):raise ValueError('source identity required')
        if op.startswith('list_'):
            fields={'page','per_page'}
            if op in ('list_comments','list_events'):fields.add('issue_number')
            if op in ('list_issues','list_pulls'):fields.add('state')
            if op=='list_issues':fields.add('labels')
            exact(args,fields);page=positive(args['page'],100);size=positive(args['per_page'],100)
            if 'issue_number' in args:positive(args['issue_number'])
            base={'list_repository_events':'issues/events','list_comments':f"issues/{args.get('issue_number')}/comments",'list_events':f"issues/{args.get('issue_number')}/events",
                  'list_issues':'issues','list_pulls':'pulls'}[op]
            query=[]
            if 'state' in args:
                if args['state'] not in ('open','closed','all'):raise ValueError('typed issue state required')
                query.append('state='+args['state'])
            if 'labels' in args:
                if not isinstance(args['labels'],list) or len(args['labels'])>1 or any(not isinstance(l,str) or l not in STATES for l in args['labels']):raise ValueError('managed list filter required')
                if args['labels']:query.append('labels='+quote(args['labels'][0],safe=''))
            query.extend([f'per_page={size}',f'page={page}'])
            pagination={'page':page,'per_page':size};return 'GET',base+'?'+'&'.join(query),None,pagination
        if op in ('get_issue','get_comment','get_pull'):
            key={'get_issue':'issue_number','get_comment':'comment_id','get_pull':'pr_number'}[op]
            exact(args,(key,));number=positive(args[key])
            return 'GET',{'get_issue':'issues/','get_comment':'issues/comments/','get_pull':'pulls/'}[op]+str(number),None,None
        if op=='get_commit':
            exact(args,('sha',))
            if not isinstance(args['sha'],str) or not re.fullmatch('[a-f0-9]{40}',args['sha']):raise ValueError('exact commit SHA required')
            return 'GET','commits/'+args['sha'],None,None
        if op=='get_ref':
            exact(args,('ref',))
            if not isinstance(args['ref'],str) or not re.fullmatch(r'main|issue-[1-9][0-9]{0,15}',args['ref']):raise ValueError('configured issue branch or main required')
            return 'GET','git/ref/heads/'+args['ref'],None,None
        if op=='post_comment':
            exact(args,('issue_number','purpose','body'));positive(args['issue_number']);text(args['body'],131072)
            if args['purpose'] not in ('refinement','handoff','question','failure','result','attempt'):raise Forbidden('comment purpose forbidden')
            return 'POST',f"issues/{args['issue_number']}/comments",{'body':args['body']},None
        if op in ('add_state','remove_state'):
            exact(args,('issue_number','from_state','to_state'));positive(args['issue_number'])
            if not isinstance(args['from_state'],str) or not isinstance(args['to_state'],str) or (args['from_state'],args['to_state']) not in TRANSITIONS or args['to_state']=='Approved':raise Forbidden('state transition forbidden')
            if op=='add_state':return 'POST',f"issues/{args['issue_number']}/labels",{'labels':[args['to_state']]},None
            return 'DELETE',f"issues/{args['issue_number']}/labels/"+quote(args['from_state'],safe=''),None,None
        if op=='add_flagged':
            exact(args,('issue_number',));positive(args['issue_number'])
            return 'POST',f"issues/{args['issue_number']}/labels",{'labels':['Flagged']},None
        if op in ('resume_answer','complete_answer'):
            exact(args,('issue_number',));positive(args['issue_number'])
            if 'attempt_id' not in effect:raise Forbidden('durable answer predecessor required')
            if op=='complete_answer':return 'DELETE',f"issues/{args['issue_number']}/labels/Waiting%20for%20you",None,None
            return 'POST',f"issues/{args['issue_number']}/labels",{'labels':['Approved']},None
        exact(args,('issue_number','head','base','sha','title','body'));positive(args['issue_number'])
        if args['head']!='issue-'+str(args['issue_number']) or args['base']!='main' or not isinstance(args['sha'],str) or not re.fullmatch('[a-f0-9]{40}',args['sha']):
            raise Forbidden('exact issue branch/candidate required')
        text(args['title'],200);text(args['body'],131072)
        return 'POST','pulls',{k:args[k] for k in ('head','base','title','body')},None

    def _authorize(self,request):
        token=self.ledger.broker_readiness_context.set(request['request_id'])
        try:
            available=self.write_ready is not None and self.write_ready()
            collection=not available and self.completed_collection_available(request)
            terminal=not available and not collection and self.terminal_tracking_available(request)
        finally:self.ledger.broker_readiness_context.reset(token)
        if (not available and not collection and not terminal) or self.authorize is None:raise Forbidden('broker writes unavailable')
        op=request['operation']
        if op in ('resume_answer','complete_answer'):
            effect=request['effect']
            try:a=self.ledger.get(effect['attempt_id'])
            except Missing:raise Forbidden('durable answer predecessor unavailable') from None
            q=a['question']
            if (a['payload']['repository']!=self.repository or a['payload']['issue_number']!=request['arguments']['issue_number'] or
                a['payload'].get('contract_version')!=2 or
                a['payload']['owner_author_id']!=self.owner_id or a['payload']['source']['source_digest']!=effect['source_digest'] or
                a['status']!='released' or (a['release_evidence'] or {}).get('generation')!=effect['generation'] or
                not q or not q['claim'] or q['consumed_by_attempt']):raise Forbidden('unconsumed validated owner answer required')
            # The independent verifier checks exact question/body/owner/scope and
            # original approval again immediately before this bounded mutation.
            if self.github is None:raise Forbidden('independent answer verification unavailable')
            if op=='resume_answer':
                try:self.github.verify_answer(a,q['claim'])
                except Exception:raise Forbidden('current owner answer cannot be confirmed') from None
        try:
            authorize=self.authorize.authorize_terminal_tracking if terminal else self.authorize
            if authorize(json.loads(canonical(request))) is not True:raise Forbidden('source/effect authorization denied')
        except Exception:raise Forbidden('source/effect authorization denied') from None

    def _event(self,c,id,body):
        encoded=canonical(body)
        if len(encoded.encode())>MAX_BODY:raise ValueError('broker receipt ceiling')
        c.execute("INSERT INTO advanced_events(kind,identity,body,recorded_at) VALUES('broker_request',?,?,?)",(id,encoded,self.ledger.clock()))

    def _outcome(self,request,receipt,status,data,page):
        if type(status)!=int or status<100 or status>599:raise ValueError('invalid upstream status')
        if not 200<=status<300:
            # 5xx, rate limiting and redirects can be ambiguous. Never replay
            # their write. No raw upstream error body or headers are exposed.
            result={**receipt,'state':'definitive_failure' if status in (400,401,403,404,422) else 'unknown','upstream_status':status}
        else:
            data=sanitize(data)
            op=request['operation'];args=request['arguments']
            if op=='post_comment':
                if (status!=201 or not isinstance(data,dict) or type(data.get('id'))!=int or data['id']<1 or
                    data.get('body')!=args['body'] or data.get('user',{}).get('id')!=self.owner_id):raise ValueError('comment receipt mismatch')
            if op in ('add_state','remove_state','add_flagged','resume_answer','complete_answer'):
                if status!=200 or not isinstance(data,list) or any(not isinstance(l,dict) or not isinstance(l.get('name'),str) for l in data):raise ValueError('label receipt mismatch')
                labels={l['name'] for l in data}
                if op=='add_state' and not {args['from_state'],args['to_state']}<=labels:raise ValueError('state addition mismatch')
                if op=='remove_state' and (args['to_state'] not in labels or args['from_state'] in labels):raise ValueError('state removal mismatch')
                if op=='add_flagged' and 'Flagged' not in labels:raise ValueError('flag receipt mismatch')
                if op=='resume_answer' and not {'Approved','Waiting for you'}<=labels:raise ValueError('answer transition mismatch')
                if op=='complete_answer' and ('Approved' not in labels or 'Waiting for you' in labels):raise ValueError('answer completion mismatch')
            if op=='create_pr':
                if (status!=201 or not isinstance(data,dict) or type(data.get('number'))!=int or data['number']<1 or
                    data.get('body')!=args['body'] or data.get('title')!=args['title'] or data.get('user',{}).get('id')!=self.owner_id or
                    data.get('head',{}).get('ref')!=args['head'] or data.get('head',{}).get('sha')!=args['sha'] or
                    data.get('head',{}).get('repo',{}).get('full_name')!=self.repository or
                    data.get('base',{}).get('ref')!='main' or data.get('base',{}).get('repo',{}).get('full_name')!=self.repository):raise ValueError('PR receipt mismatch')
            if page:
                if not isinstance(data,list) or len(data)>page['per_page']:raise ValueError('invalid broker page')
                ids=[x.get('id') for x in data if isinstance(x,dict)]
                if len(ids)!=len(data) or any(type(i)!=int or i<1 for i in ids) or len(ids)!=len(set(ids)):raise ValueError('duplicate or invalid page identities')
                complete=len(data)<page['per_page'];next_page=None if complete else page['page']+1
                if next_page and next_page>100:raise ValueError('pagination ceiling reached before completion')
                page={**page,'complete':complete,'next_page':next_page}
            result={**receipt,'state':'confirmed','upstream_status':status,'data':data,'pagination':page}
        if len(canonical(result).encode())>MAX_BODY-4096:raise ValueError('broker response ceiling')
        return result

    def receipt(self,id,*,role):
        if role!='orchestrator':raise Forbidden('orchestrator role required')
        identity(id)
        with self._read_lock:
            cached = self._cached_read(id)
            if cached is not None: return cached
        with self.ledger.connect() as c:
            row=c.execute("SELECT body FROM advanced_events WHERE kind='broker_request' AND identity=? ORDER BY sequence DESC LIMIT 1",(id,)).fetchone()
        if not row:raise Missing(id)
        value=json.loads(row[0])
        if value['state']=='confirmed' and value['operation'] in WRITES and hasattr(self.authorize,'confirmed'):
            intent=self.ledger.evidence_history('broker_intent',id)[0]['body']['request']
            self.authorize.confirmed(intent,value)
        return {**value,'state':'unknown'} if value['state']=='intent' else value

    def _request(self,method,path,body):
        # A fresh GET has no external effect to duplicate. Retry only transient
        # transport/server failures, once, within the transport's existing
        # per-call deadline. Never retry writes, rate limits, auth errors,
        # redirects or malformed responses. Stored receipts remain immutable.
        for attempt in range(2 if method=='GET' else 1):
            try:result=self.transport.request(method,path,body)
            except OSError:
                if method=='GET' and attempt==0:continue
                raise
            if method=='GET' and attempt==0 and result[0] in (500,502,503,504):continue
            return result

    def execute(self,request,*,role):
        method,path,body,page=self.plan(request,role)
        id=request['request_id'];hash=digest(request);write=request['operation'] in WRITES
        if not write:
            return self._read(request, method, path, body, page)
        with self._read_lock, self.ledger.tx() as c:
            if self._cached_read(id) is not None:
                raise Conflict('immutable broker request conflict')
            old=c.execute("SELECT body FROM advanced_events WHERE kind='broker_request' AND identity=? ORDER BY sequence DESC LIMIT 1",(id,)).fetchone()
            if old:
                value=json.loads(old[0])
                if value['request_hash']!=hash:raise Conflict('immutable broker request conflict')
                return {**value,'state':'unknown'} if value['state']=='intent' else value
            if write:
                effect_identity={'repository':self.repository,'operation':request['operation'],'effect':request['effect'],
                    'issue_number':request['arguments']['issue_number'],'purpose':request['arguments'].get('purpose')}
                base_effect_key=digest(effect_identity)
                transition={k:request['arguments'][k] for k in ('from_state','to_state') if k in request['arguments']}
                effect_key=digest({**effect_identity,'transition':transition}) if transition else base_effect_key
                if transition and c.execute("SELECT 1 FROM advanced_events WHERE kind='broker_effect' AND identity=? LIMIT 1",(base_effect_key,)).fetchone():
                    raise Conflict('historical transition effect requires exact original reconciliation')
                registered=c.execute("SELECT body FROM advanced_events WHERE kind='broker_effect' AND identity=? LIMIT 1",(effect_key,)).fetchone()
                if registered:raise Conflict('effect already registered; reconcile original request')
                c.execute("INSERT INTO advanced_events(kind,identity,body,recorded_at) VALUES('broker_effect',?,?,?)",(effect_key,canonical({'request_id':id}),self.ledger.clock()))
            receipt={'request_id':id,'request_hash':hash,'operation':request['operation'],'role':role,'repository':self.repository,
                     'effect':request['effect'],'intended_effect_hash':digest({'method':method,'path':path,'body':body}),
                     'state':'intent','upstream_status':None,'data':None,'pagination':None,'recorded_at':self.ledger.clock()}
            c.execute("INSERT INTO advanced_events(kind,identity,body,recorded_at) VALUES('broker_intent',?,?,?)",
                (id,canonical({'request':request,'method':method,'path':path}),self.ledger.clock()))
            self._event(c,id,receipt)
        if write:
            try:self._authorize(request)
            except Forbidden:
                with self.ledger.tx() as c:self._event(c,id,{**receipt,'state':'definitive_failure','upstream_status':403})
                raise
        try:status,data=self._request(method,path,body)
        except Exception:
            result={**receipt,'state':'unknown'}
        else:
            try:result=self._outcome(request,receipt,status,data,page)
            except (ValueError,TypeError,KeyError):
                if not write:raise
                result={**receipt,'state':'unknown','upstream_status':status if type(status)==int and 100<=status<=599 else None}
        result['completed_at']=self.ledger.clock()
        with self.ledger.tx() as c:self._event(c,id,result)
        if write and result['state']=='confirmed' and hasattr(self.authorize,'confirmed'):self.authorize.confirmed(request,result)
        return result


class GitHubTransport:
    """Fixed TLS REST origin with no redirects, proxy environment or write retry."""
    def __init__(self,repository,token_file,*,connection=None):
        if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',repository):raise ValueError('fixed GitHub repository required')
        import http.client
        from contextvars import ContextVar
        self._budget=ContextVar('github_transport_deadline',default=None)
        self.repository=repository;self.token_file=token_file;self.connection=connection or http.client.HTTPSConnection

    @contextmanager
    def bounded(self,deadline):
        old=self._budget.get();token=self._budget.set(min(old,deadline) if old is not None else deadline)
        try:yield
        finally:self._budget.reset(token)

    def request(self,method,path,body=None):
        import time
        from .config import secret
        patterns={
            'GET':r'(?:issues(?:/events|/[1-9][0-9]*(?:/(?:comments|events))?|/comments/[1-9][0-9]*)?|pulls(?:/[1-9][0-9]*)?|commits/[a-f0-9]{40}|git/ref/heads/(?:main|issue-[1-9][0-9]*))(?:\?[A-Za-z0-9_=&%+-]+)?',
            'POST':r'(?:issues/[1-9][0-9]*/(?:comments|labels)|pulls)',
            'DELETE':r'issues/[1-9][0-9]*/labels/[A-Za-z0-9_%+-]+'}
        if method not in patterns or not isinstance(path,str) or len(path)>4096 or not re.fullmatch(patterns[method],path):
            raise ValueError('closed GitHub REST route required')
        encoded=None if body is None else canonical(body).encode()
        if encoded is not None and len(encoded)>MAX_BODY:raise ValueError('GitHub request ceiling')
        token=secret(self.token_file)
        if not re.fullmatch(r'[A-Za-z0-9_.-]{32,4096}',token):raise ValueError('private scoped GitHub token required')
        remaining=5 if self._budget.get() is None else min(5,self._budget.get()-time.monotonic())
        if remaining<=0:raise TimeoutError('GitHub source budget exhausted')
        connection=self.connection('api.github.com',timeout=remaining);end=time.monotonic()+remaining
        try:
            connection.request(method,'/repos/'+self.repository+'/'+path,body=encoded,headers={
                'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','Content-Type':'application/json',
                'X-GitHub-Api-Version':'2026-03-10','User-Agent':'factory-runner/factory'})
            response=connection.getresponse();status=response.status
            if not 200<=status<300:return status,None
            chunks=[];size=0
            while True:
                remaining=end-time.monotonic()
                if remaining<=0:raise TimeoutError('bounded GitHub response deadline')
                sock=getattr(connection,'sock',None) or getattr(getattr(getattr(response,'fp',None),'raw',None),'_sock',None)
                if sock is not None:sock.settimeout(remaining)
                part=response.read1(min(65536,2*1024*1024+1-size))
                if time.monotonic()>=end:raise TimeoutError('bounded GitHub response deadline')
                if not part:break
                chunks.append(part);size+=len(part)
                if size>2*1024*1024:raise ValueError('GitHub response ceiling')
            raw=b''.join(chunks)
            if not raw:return status,None
            def pairs(items):
                value={}
                for k,v in items:
                    if k in value:raise ValueError('duplicate GitHub response key')
                    value[k]=v
                return value
            def invalid(value):raise ValueError('nonfinite GitHub response')
            return status,json.loads(raw,object_pairs_hook=pairs,parse_constant=invalid)
        finally:connection.close()
