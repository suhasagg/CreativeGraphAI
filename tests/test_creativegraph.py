import io,json,uuid,copy
from datetime import date,timedelta
from concurrent.futures import ThreadPoolExecutor
import httpx,pytest
from fastapi.testclient import TestClient
from PIL import Image
from creativegraph.demo import demo_graph
from creativegraph.models import Graph,Scenario,RunRequest
from creativegraph.workflow import Workflow,evaluator
from creativegraph.engine import affected,forecast
from creativegraph.api import create_app
from creativegraph.adobe import Firefly
from creativegraph.advisory import Advisor
from creativegraph.media import inspect

ADMIN='admin-token-000000000000000000000001'; REVIEW='review-token-00000000000000000000001'; OTHER='other-token-00000000000000000000001'; SAME='same-person-review-00000000000000001'; VIEWER='viewer-token-0000000000000000000001'
def headers(t):return {'Authorization':'Bearer '+t}
@pytest.fixture
def client(tmp_path):
    tokens=[dict(token=t,tenant=ten,actor=a,role=r) for t,ten,a,r in [(ADMIN,'t1','alice','admin'),(REVIEW,'t1','bob','reviewer'),(OTHER,'t2','carol','admin'),(SAME,'t1','alice','reviewer'),(VIEWER,'t1','eve','viewer')]]
    with TestClient(create_app(tmp_path/'test.db',json.dumps(tokens),'local')) as c:yield c

def replacement():return Scenario(question='Replace homepage hero with lifestyle image',target_id='hero-01',replacement_id='hero-02',mode='creative_replacement',ctr_lift=.1,conversion_lift=.05)
def run(c,sc=None,key='key-1'):
    r=c.post('/api/runs',headers=headers(ADMIN),json={'scenario':(sc or replacement()).model_dump(mode='json'),'idempotency_key':key});assert r.status_code==201,r.text;return r.json()
def seed(c):assert c.post('/api/demo',headers=headers(ADMIN)).status_code==201
def approval(result):return {'expected_digest':result['digest'],'decision':'approve','reason':'independent review of sample evidence'}

def test_transitive_expired_rights():
    r=Workflow().run(demo_graph(),Scenario(question='Find all derivatives',target_id='stock-01',mode='rights_review'))
    assert r['impact']['campaigns']==['winter-social','winter-web']; assert len(r['impact']['assets'])==3
    assert {f['asset_id'] for f in r['rights']['findings']}=={'stock-01'}
    assert max(len(f['path']) for f in r['rights']['findings'])==2
    assert not r['policy']['eligible_for_review']

def test_forecast_exact():
    r=Workflow().run(demo_graph(),replacement());f=r['forecast'];assert f['baseline_usd']==27000;assert f['scenario_usd']==31185;assert f['delta_usd']==4185;assert f['low_usd']<=f['scenario_usd']<=f['high_usd'];assert r['policy']['eligible_for_review']

def test_brand_migration():
    r=Workflow().run(demo_graph(),Scenario(question='Change logo',target_id='brand-01',mode='brand_change',new_logo_version='v3'));assert len(r['impact']['campaigns'])==4;assert len(r['brand']['findings'])==6

def test_cycle_and_wrong_types():
    g=demo_graph().model_dump(mode='json');g['edges'].append(dict(source='stock-01',target='social-01',kind='DERIVED_FROM'))
    with pytest.raises(ValueError):Graph.model_validate(g)
    g=demo_graph().model_dump(mode='json');g['edges'].append(dict(source='homepage',target='brand-01',kind='USES'))
    with pytest.raises(ValueError):Graph.model_validate(g)

def test_missing_and_derivative_rights_fail_closed():
    g=demo_graph(); g.assets[0].rights.derivatives_allowed=False;g.assets[0].rights.expires=None
    r=Workflow().run(g,Scenario(question='trace rights',target_id='stock-01',mode='rights_review'))
    assert all('derivative use prohibited' in f['reasons'] and 'license expiry unknown' in f['reasons'] for f in r['rights']['findings'])

def test_replacement_preserves_brand():
    g=demo_graph();g.edges=[e for e in g.edges if e.source!='hero-02'];r=Workflow().run(g,replacement());assert not r['policy']['eligible_for_review'];assert any('replacement must preserve target brand associations' in f['reasons'] for f in r['brand']['findings'])

def test_replay_detects_tampering():
    g=demo_graph();r=Workflow().run(g,replacement());r['graph']=g.model_dump(mode='json');r['forecast']['delta_usd']=9999999;assert evaluator(r)['evaluation']['mismatched_fields']==['forecast']

def test_tenant_and_rbac(client):
    assert client.get('/api/graph').status_code==401;seed(client)
    assert client.get('/api/graph',headers=headers(OTHER)).status_code==404
    assert client.post('/api/demo',headers=headers(REVIEW)).status_code==403
    assert client.get('/api/outbox',headers=headers(VIEWER)).status_code==403
    r=run(client);assert client.get('/api/runs/'+r['id'],headers=headers(OTHER)).status_code==404

def test_idempotency_and_atomic_review(client):
    seed(client);r=run(client);assert run(client)['id']==r['id'];assert client.post('/api/runs',headers=headers(ADMIN),json={'scenario':replacement().model_copy(update={'question':'different'}).model_dump(mode='json'),'idempotency_key':'key-1'}).status_code==409
    path='/api/runs/'+r['id']+'/review';a=approval(r)
    assert client.post(path,headers=headers(SAME),json=a).status_code==403
    assert client.post(path,headers=headers(REVIEW),json={**a,'expected_digest':'0'*64}).status_code==409
    assert client.post(path,headers=headers(REVIEW),json=a).json()['status']=='approved'
    assert client.post(path,headers=headers(REVIEW),json=a).status_code==409
    assert len(client.get('/api/outbox',headers=headers(REVIEW)).json())==1

def test_stale_graph_approval(client):
    seed(client);r=run(client);g=client.get('/api/graph',headers=headers(ADMIN)).json();req={'expected_version':g['version'],'graph':g['graph']}
    assert client.put('/api/graph',headers=headers(ADMIN),json=req).status_code==200
    assert client.put('/api/graph',headers=headers(ADMIN),json=req).status_code==409
    assert client.post('/api/runs/'+r['id']+'/review',headers=headers(REVIEW),json=approval(r)).status_code==409

def test_historical_review_is_not_eligible():
    r=Workflow().run(demo_graph(),replacement().model_copy(update={'as_of':date.today()-timedelta(days=1)}));assert not r['policy']['eligible_for_review']

def test_concurrent_review_single_outbox(client):
    seed(client);r=run(client);path='/api/runs/'+r['id']+'/review'
    with ThreadPoolExecutor(max_workers=2) as pool:codes=list(pool.map(lambda _:client.post(path,headers=headers(REVIEW),json=approval(r)).status_code,range(2)))
    assert sorted(codes)==[200,409];assert len(client.get('/api/outbox',headers=headers(REVIEW)).json())==1

def test_image_ingestion(client):
    b=io.BytesIO();Image.new('RGB',(32,16),'#173c36').save(b,format='PNG');data=b.getvalue()
    result=client.post('/api/media',headers=headers(ADMIN),content=data);assert result.status_code==201;meta=result.json();assert meta['dominant_colors']==['#173c36'];assert client.get('/api/media/'+meta['digest'],headers=headers(ADMIN)).content==data
    assert client.get('/api/media/'+meta['digest'],headers=headers(OTHER)).status_code==404
    assert client.post('/api/media',headers=headers(ADMIN),content=b'bad').status_code==422
    assert client.post('/api/media',headers=headers(ADMIN),content=b'x'*(7*1024*1024)).status_code==413

def test_firefly_adapter_mock():
    def handle(req):
        if 'adobelogin' in req.url.host:return httpx.Response(200,json={'access_token':'mock'})
        assert req.headers['authorization']=='Bearer mock';assert req.headers['x-api-key']=='client';assert json.loads(req.content)['prompt']=='test perfume campaign';return httpx.Response(200,json={'outputs':[{'image':{'url':'https://example.invalid/image'}}]})
    assert Firefly('client','secret',httpx.MockTransport(handle)).generate('test perfume campaign')['outputs']

def test_advisory_rejects_unknown_evidence():
    def handle(req):return httpx.Response(200,json={'choices':[{'message':{'content':json.dumps({'creative_direction':'test','experiment':'test','evidence_ids':['unknown']})}}]})
    r=Workflow(advisor=Advisor('key','model',httpx.MockTransport(handle))).run(demo_graph(),replacement());assert r['advisory']['status']=='unavailable';assert r['policy']['eligible_for_review']

def test_native_langgraph_parity():
    pytest.importorskip('langgraph');g=demo_graph();s=replacement();a=Workflow('local').run(g,s);b=Workflow('langgraph').run(g,s);a.pop('engine');b.pop('engine');assert a==b
