"""Bounded authenticated API. Dispatch is quick; coding never runs in this process."""
import hmac
import json
import uuid
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from .contracts import MAX_BODY, validate
from .ledger import Conflict, Missing

def create_app(ledger, bearer, repository, owner_id, models, dispatch=None, ready=None, observe=None, github=None, *, advanced=False, broker=None):
    if len(bearer)<32: raise ValueError('bearer too short')
    app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
    class Boundary:
        def __init__(self, app): self.app=app
        async def __call__(self, scope, receive, send):
            if scope['type']!='http': return await self.app(scope,receive,send)
            auth=[value for key,value in scope.get('headers',[]) if key==b'authorization']
            if len(auth)!=1 or not hmac.compare_digest(auth[0], ('Bearer '+bearer).encode()):
                return await JSONResponse({'error':'unauthorized'},401)(scope,receive,send)
            chunks=[]; size=0
            while True:
                msg=await receive()
                if msg['type']=='http.disconnect': return
                chunk=msg.get('body',b''); size+=len(chunk)
                if size>MAX_BODY:
                    return await JSONResponse({'error':'body too large'},413)(scope,receive,send)
                chunks.append(chunk)
                if not msg.get('more_body',False): break
            delivered=False
            async def replay():
                nonlocal delivered
                if not delivered:
                    delivered=True
                    return {'type':'http.request','body':b''.join(chunks),'more_body':False}
                return await receive()
            await self.app(scope,replay,send)
    app.add_middleware(Boundary)
    def response(status,data): return JSONResponse(data,status)
    def unique_object(pairs):
        value={}
        for key,item in pairs:
            if key in value: raise ValueError('duplicate JSON key')
            value[key]=item
        return value
    async def body(request,kind):
        try: return validate(kind,json.loads(await request.body(),object_pairs_hook=unique_object))
        except Exception: raise ValueError('invalid contract') from None
    def identity(id):
        try:
            if str(uuid.UUID(id))!=id: raise ValueError()
        except Exception: raise ValueError('invalid attempt UUID') from None
    def legacy_target(id):
        if advanced:raise ValueError('retired protocol mutations disabled in advanced mode')
        identity(id)
        if ledger.get(id)['payload'].get('contract_version')==2:raise ValueError('advanced mutation requires v2 protocol')
    @app.exception_handler(ValueError)
    async def bad(request,exc): return response(422,{'error':str(exc)[:200]})
    @app.exception_handler(Conflict)
    async def conflict(request,exc): return response(409,{'error':str(exc)[:200]})
    @app.exception_handler(Missing)
    async def missing(request,exc): return response(404,{'error':'unknown attempt; reconcile before replacement'})
    @app.post('/v2/github/operations')
    async def broker_operation(request:Request):
        from .github_broker import Forbidden,WRITES
        from starlette.concurrency import run_in_threadpool
        if not advanced or broker is None:return response(503,{'error':'typed GitHub broker unavailable'})
        try:
            value=json.loads(await request.body(),object_pairs_hook=unique_object)
            # n8n VM forbids the property name 'arguments'. Keep canonical
            # stored request hashes stable while accepting its typed wire alias.
            if isinstance(value,dict) and 'parameters' in value and 'arguments' not in value:
                value={**value,'arguments':value['parameters']};value.pop('parameters')
            # Exact readback remains a separate GET while admission is paused.
            if isinstance(value,dict) and value.get('operation') in WRITES and (ready is None or not ready()) and not broker.terminal_tracking_available(value):
                return response(503,{'error':'broker writes paused'})
            return await run_in_threadpool(broker.execute,value,role='orchestrator')
        except Forbidden:return response(403,{'error':'typed GitHub operation forbidden'})

    @app.post('/v2/github/dispatch')
    async def broker_dispatch(request:Request):
        result=await broker_operation(request)
        if isinstance(result,JSONResponse):return result
        state=result['state'];status=result['upstream_status']
        headers={'X-Factory-Request-Id':result['request_id'],'X-Factory-State':state}
        if result.get('pagination') is not None:headers['X-Factory-Pagination']=json.dumps(result['pagination'],separators=(',',':'))
        if state in ('confirmed','definitive_failure') and type(status)==int:
            return JSONResponse(result.get('data'),status,headers=headers)
        return JSONResponse({'error':'typed operation unconfirmed','request_id':result['request_id']},503 if status in (502,503,504) else 409,headers=headers)

    @app.get('/v2/github/operations/{request_id}')
    def broker_receipt(request_id:str):
        if not advanced or broker is None:return response(503,{'error':'typed GitHub broker unavailable'})
        return broker.receipt(request_id,role='orchestrator')

    @app.get('/v1/health')
    async def health():
        s=ledger.slot(); ok=not s['hold_reason'] and (ready() if ready else s['attempt_id'] is None)
        return response(200 if ok else 503,{'healthy':ok})
    @app.get('/v2/health')
    async def advanced_health():
        s=ledger.slot();ok=advanced and ready is not None and ready() and not s['hold_reason']
        return response(200 if ok else 503,{'alive':True,'healthy':bool(ok),'protocol_version':2,
            'execution_backend':'docker-v1','result_versions':[3],'schema_version':ledger.schema_version()})
    @app.get('/v1/retries')
    async def retries(): return ledger.retries()
    @app.get('/v1/questions')
    async def questions(): return ledger.questions()
    @app.put('/v1/attempts/{id}/answer')
    async def answer(id,request:Request):
        identity(id)
        if request.url.path.startswith('/v1/'):legacy_target(id)
        claim=await body(request,'answer')
        if github is None: return response(503,{'error':'independent source verifier unavailable'})
        a=ledger.get(id)
        try: github.verify_answer(a,claim)
        except Exception: raise Conflict('current answer/source cannot be confirmed') from None
        return ledger.claim_answer(id,claim)
    @app.get('/v1/slot')
    async def slot(): return ledger.slot()
    @app.get('/v1/attempts/{id}')
    async def read(id):
        identity(id)
        if observe: observe(id)
        return ledger.get(id)
    @app.put('/v1/attempts/{id}/reservation')
    async def reserve(id,request:Request):
        if advanced:return response(403,{'error':'legacy task admission disabled in advanced mode'})
        identity(id); p=await body(request,'reservation')
        if p['repository']!=repository or p['owner_author_id']!=owner_id or p['model_config'] not in models: raise ValueError('target/model not allowed')
        if ready is not None and not ready(): raise Conflict('startup reconciliation required')
        status,a=ledger.reserve(id,p); return response(status,{**a,'generation':ledger.slot()['generation']})
    @app.put('/v2/attempts/{id}/reservation')
    async def advanced_reserve(id,request:Request):
        identity(id);p=await body(request,'reservation_v2')
        if not advanced or ready is None or not ready():return response(503,{'error':'advanced admission is not ready'})
        if p['repository']!=repository or p['owner_author_id']!=owner_id or p['model_config'] not in models:
            raise ValueError('target/model not allowed')
        status,a=ledger.reserve(id,p)
        return response(status,{**a,'generation':ledger.slot()['generation']})
    def accept_start(id, start_body):
        status,a=ledger.accept(id,start_body)
        if status==202 and dispatch:
            try: dispatch(id)
            except Exception:
                ledger.hold(id,'dispatch acknowledgement unknown')
                return response(503,{'error':'accepted; dispatch unknown; reconcile same attempt'})
        return response(status,a)
    @app.post('/v1/attempts/{id}/start')
    async def start(id,request:Request):
        identity(id)
        if advanced:return response(403,{'error':'legacy dispatch disabled in advanced mode'})
        legacy_target(id)
        return accept_start(id, await body(request,'start'))
    @app.post('/v2/attempts/{id}/start')
    async def advanced_start(id,request:Request):
        identity(id)
        if not advanced or ready is None or not ready():return response(503,{'error':'advanced admission is not ready'})
        if ledger.get(id)['payload'].get('contract_version')!=2:raise ValueError('advanced attempt required')
        return accept_start(id,await body(request,'start'))
    @app.post('/v1/attempts/{id}/recover-start')
    @app.post('/v2/attempts/{id}/recover-start')
    async def recover_start(id,request:Request):
        identity(id)
        if request.url.path.startswith('/v2/'):
            if not advanced or ready is None or not ready():return response(503,{'error':'advanced admission is not ready'})
            if ledger.get(id)['payload'].get('contract_version')!=2:raise ValueError('advanced attempt required')
        else:
            if advanced:return response(403,{'error':'legacy dispatch disabled in advanced mode'})
            legacy_target(id)
        start_body = await body(request,'start')
        attempt = ledger.get(id)
        if not attempt['start_body']:
            effects = {effect['kind']: effect for effect in attempt['effects']}
            building, marker = effects.get('building', {}), effects.get('attempt', {})
            marker_id = start_body['building']['marker_comment_id']
            if (building.get('status') != 'confirmed'
                    or building.get('external') != {'state': 'Building', 'issue_number': attempt['issue_number']}
                    or marker.get('status') != 'confirmed' or marker.get('external') != {'comment_id': marker_id}):
                raise Conflict('reserved submission needs owner recovery')
            if github is None:
                return response(503, {'error': 'independent source verifier unavailable'})
            try:
                github.verify(attempt['payload'], marker_id=marker_id)
                remote_marker = github.read(f"issues/comments/{marker_id}")
                if remote_marker['body'] != marker['content']['body']:
                    raise ValueError('marker content differs from receipt')
                if attempt['payload']['authorization']['kind'] == 'retry':
                    github.verify_retry(ledger.get(attempt['predecessor']), attempt['payload'])
            except Exception:
                raise Conflict('reserved approval or exact attempt marker cannot be confirmed') from None
        return accept_start(id, start_body)
    @app.put('/v1/attempts/{id}/cancellation')
    async def cancel(id,request:Request):
        legacy_target(id); status,a=ledger.cancel(id,await body(request,'cancellation'))
        if observe: observe(id)
        return response(status,ledger.get(id))
    @app.put('/v1/attempts/{id}/effects/{kind}')
    async def effect(id,kind,request:Request): legacy_target(id); return ledger.effect(id,kind,await body(request,'effect'))
    @app.post('/v1/attempts/{id}/release')
    async def release(id,request:Request): legacy_target(id); return ledger.release(id,await body(request,'release'))
    async def advanced_read(id):
        identity(id)
        if observe:observe(id)
        value=ledger.get(id)
        if value['payload'].get('contract_version')!=2:raise ValueError('advanced attempt required')
        return value
    @app.put('/v2/attempts/{id}/cancellation')
    async def advanced_cancel(id,request:Request):
        await advanced_read(id)
        status,a=ledger.cancel(id,await body(request,'cancellation'))
        if observe:observe(id)
        return response(status,ledger.get(id))
    @app.put('/v2/attempts/{id}/effects/{kind}')
    async def advanced_effect(id,kind,request:Request):
        await advanced_read(id)
        return ledger.effect(id,kind,await body(request,'effect'))
    @app.post('/v2/attempts/{id}/release')
    async def advanced_release(id,request:Request):
        await advanced_read(id)
        return ledger.release(id,await body(request,'release_v2'))
    @app.put('/v2/attempts/{id}/answer')
    async def advanced_answer(id,request:Request):
        await advanced_read(id)
        return await answer(id,request)
    app.add_api_route('/v2/attempts/{id}',advanced_read,methods=['GET'])
    app.add_api_route('/v2/slot',slot,methods=['GET'])
    @app.get('/v2/questions')
    async def advanced_questions():return [a for a in ledger.questions() if a['payload'].get('contract_version')==2]
    @app.get('/v2/retries')
    async def advanced_retries():return [a for a in ledger.retries() if a['payload'].get('contract_version')==2]
    return app
