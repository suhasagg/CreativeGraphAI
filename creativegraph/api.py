import os,logging,re
from pathlib import Path
from fastapi import FastAPI,Depends,HTTPException,Request
from fastapi.responses import JSONResponse,Response
from fastapi.staticfiles import StaticFiles
from .auth import authenticate,require,load_tokens
from .models import GraphUpdate,RunRequest,Approval
from .engine import digest
from .store import Store,Conflict,Missing,Forbidden
from .workflow import Workflow
from .demo import demo_graph
from .media import inspect,MAX_BYTES

class BodyLimit:
    """Limit request bodies even for chunked requests; no unbounded buffering."""
    def __init__(self,app,max_bytes=6*1024*1024):self.app=app;self.max_bytes=max_bytes
    async def __call__(self,scope,receive,send):
        if scope['type']!='http':return await self.app(scope,receive,send)
        headers=dict(scope.get('headers',[])); raw=headers.get(b'content-length',b'0')
        try: oversize=int(raw)>self.max_bytes
        except ValueError: oversize=True
        if oversize:return await JSONResponse({'detail':'request too large'},413)(scope,receive,send)
        if scope['method'] in ('POST','PUT','PATCH'):
            body=bytearray()
            while True:
                msg=await receive()
                if msg['type']=='http.disconnect':return
                body.extend(msg.get('body',b''))
                if len(body)>self.max_bytes:return await JSONResponse({'detail':'request too large'},413)(scope,receive,send)
                if not msg.get('more_body'):break
            sent=False
            async def replay():
                nonlocal sent
                if not sent:sent=True;return {'type':'http.request','body':bytes(body),'more_body':False}
                return await receive()
            return await self.app(scope,replay,send)
        return await self.app(scope,receive,send)

def create_app(db_path=None,tokens_json=None,engine=None):
    store=Store(db_path or os.getenv('CREATIVEGRAPH_DB','creativegraph.db')); workflow=Workflow(engine or os.getenv('WORKFLOW_ENGINE','local'))
    app=FastAPI(title='CreativeGraph AI',version='1.0.0');app.state.tokens=load_tokens(tokens_json);app.add_middleware(BodyLimit)
    @app.middleware('http')
    async def headers(request,call_next):
        response=await call_next(request)
        response.headers['X-Content-Type-Options']='nosniff';response.headers['Referrer-Policy']='no-referrer';response.headers['X-Frame-Options']='DENY';response.headers['Cache-Control']='no-store'
        if not request.url.path.startswith('/docs') and not request.url.path.startswith('/redoc'):response.headers['Content-Security-Policy']="default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' blob:; object-src 'none'; frame-ancestors 'none'; base-uri 'none'"
        return response
    for exc,status in ((Conflict,409),(Missing,404),(Forbidden,403),(ValueError,422)):
        def handler_for(code):
            async def handler(request,exc):return JSONResponse({'detail':str(exc)},code)
            return handler
        app.add_exception_handler(exc,handler_for(status))
    @app.get('/healthz')
    def health():return {'status':'ok','engine':workflow.mode}
    @app.get('/api/me')
    def me(p=Depends(authenticate)):return {'tenant':p.tenant,'actor':p.actor,'role':p.role}
    @app.get('/api/graph')
    def graph(version:int|None=None,p=Depends(authenticate)):return store.graph(p.tenant,version)
    @app.put('/api/graph')
    def update(req:GraphUpdate,p=Depends(authenticate)):
        require(p,'admin');return store.put_graph(p.tenant,p.actor,req.expected_version,req.graph)
    @app.post('/api/demo',status_code=201)
    def seed(p=Depends(authenticate)):
        require(p,'admin');return store.put_graph(p.tenant,p.actor,0,demo_graph())
    @app.post('/api/runs',status_code=201)
    def run(req:RunRequest,p=Depends(authenticate)):
        require(p,'admin','analyst'); h=digest(req.model_dump(mode='json')); existing=store.by_key(p.tenant,p.actor,req.idempotency_key,h)
        if existing:return existing
        snap=store.graph(p.tenant,req.graph_version); result=workflow.run(snap.graph,req.scenario)
        return store.save_run(p.tenant,p.actor,req.idempotency_key,h,snap,result)
    @app.get('/api/runs')
    def runs(p=Depends(authenticate)):return store.list_rows(p.tenant,'runs')
    @app.get('/api/runs/{rid}')
    def get_run(rid:str,p=Depends(authenticate)):return store.get_run(p.tenant,rid)
    @app.post('/api/runs/{rid}/review')
    def review(rid:str,req:Approval,p=Depends(authenticate)):
        require(p,'reviewer');return store.approve(p.tenant,p.actor,rid,req)
    @app.get('/api/audit')
    def audit(p=Depends(authenticate)):
        require(p,'admin','reviewer');return store.list_rows(p.tenant,'audit')
    @app.get('/api/outbox')
    def outbox(p=Depends(authenticate)):
        require(p,'admin','reviewer');return store.list_rows(p.tenant,'outbox')
    @app.post('/api/media',status_code=201)
    async def upload(request:Request,p=Depends(authenticate)):
        require(p,'admin');data=await request.body()
        from starlette.concurrency import run_in_threadpool
        meta=await run_in_threadpool(inspect,data)
        return await run_in_threadpool(store.save_media,p.tenant,p.actor,data,meta)
    @app.get('/api/media/{sha}')
    def media(sha:str,p=Depends(authenticate)):
        if not re.fullmatch('[a-f0-9]{64}',sha):raise HTTPException(404,'media not found')
        data,meta=store.get_media(p.tenant,sha)
        return Response(data,media_type={'PNG':'image/png','JPEG':'image/jpeg','WEBP':'image/webp'}[meta['format']])
    web=Path(__file__).resolve().parents[1]/'web';app.mount('/',StaticFiles(directory=web,html=True),name='web')
    return app
