import httpx
import pytest
from openai import APITimeoutError
from pydantic import ValidationError
from app.schemas import QuantityAnalysis as AnalysisResult
from app.services import ai_analysis

def result():
    return {'drawing_type':'residential_floor_plan','page_summary':'Test candidates','scale_candidates':[], 'warnings':['Incomplete coverage'], 'detected_items':[{'category':'door','location':'Hall','method':'count','inputs':'count=1','component_id':'D1','label':'Interior door','geometry':{'type':'point','point':{'x':.5,'y':.5}},'quantity':1,'unit':'EA','confidence':.8,'reasoning_summary':'Visible door swing','evidence_type':'detected_object'},{'category':'wall','location':'Hall','method':'linear','inputs':'','component_id':'','label':'Wall candidate','geometry':{'type':'line','points':[{'x':0,'y':0},{'x':1,'y':0}]},'quantity':999,'unit':'LF','confidence':.7,'reasoning_summary':'Approximate wall line','evidence_type':'detected_object'}]}

def uploaded(client):
    from test_api import upload,new_project
    p=upload(client,new_project(client)['id'],1)
    return p,p['sheets'][0]['id']

def test_schema_rejects_invalid():
    for change in [('quantity',-1),('unit','meters'),('confidence',2)]:
        r=result();r['detected_items'][0][change[0]]=change[1]
        with pytest.raises(ValidationError):AnalysisResult.model_validate(r)
    r=result();r['detected_items'][0]['geometry']['point']['x']=1.1
    with pytest.raises(ValidationError):AnalysisResult.model_validate(r)

def test_structured_output_supported_schema():
    from openai.lib._pydantic import to_strict_json_schema
    s=to_strict_json_schema(AnalysisResult)
    assert s['additionalProperties'] is False
    assert 'discriminator' not in str(s)

def test_valid_ai_never_measures_or_approves(client,monkeypatch):
    p,sid=uploaded(client);monkeypatch.setenv('RCD_LLM_API_KEY','test-key')
    monkeypatch.setattr(ai_analysis,'request_analysis',lambda s,scope:AnalysisResult.model_validate(result() if scope=="doors and windows" else dict(result(),detected_items=result()["detected_items"][1:] if scope.startswith("ceilings") else [])))
    r=client.post(f'/api/sheets/{sid}/analyze');assert r.status_code==202
    job=client.get('/api/analysis/'+r.json()['id']).json();assert job['status']=='completed'
    items=client.get('/api/projects/'+p['id']).json()['items'];assert len(items)==2
    assert all(i['review_status']=='Needs Review' for i in items)
    assert next(i for i in items if i['category']=='wall')['quantity']==0
    assert all(i['original_ai'] for i in items)

@pytest.mark.parametrize('failure',['timeout','invalid','api'])
def test_ai_failure_preserves_data(client,monkeypatch,failure):
    p,sid=uploaded(client);monkeypatch.setenv('RCD_LLM_API_KEY','test-key')
    def fail(s,scope):
        if failure=='timeout':raise APITimeoutError(request=httpx.Request('POST','https://llm.rcd.clemson.edu/v1/chat/completions'))
        if failure=='invalid':AnalysisResult.model_validate({'unexpected':'bad'})
        raise RuntimeError('secret response should not leak')
    monkeypatch.setattr(ai_analysis,'request_analysis',fail)
    r=client.post(f'/api/sheets/{sid}/analyze');assert r.status_code==202
    job=client.get('/api/analysis/'+r.json()['id']).json()
    assert job['status']=='failed' and 'secret' not in job['error']
    assert len(client.get('/api/projects/'+p['id']).json()['sheets'])==1
    assert len(client.get('/api/projects/example').json()['items'])==23
    assert len(client.get('/api/projects/'+p['id']).json()['items'])==0

def test_official_sdk_request_contract(client,monkeypatch):
    from types import SimpleNamespace
    p,sid=uploaded(client)
    from app.database import db,get
    with db() as c:s=get(c,'sheets',sid)
    seen={}
    class FakeClient:
        def __init__(self,**kwargs):seen['client']=kwargs;self.chat=SimpleNamespace(completions=self)
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def create(self,**kwargs):
            seen.update(kwargs)
            return SimpleNamespace(choices=[SimpleNamespace(finish_reason='stop',message=SimpleNamespace(content=AnalysisResult.model_validate(result()).model_dump_json()))])
    monkeypatch.setattr(ai_analysis,'OpenAI',FakeClient)
    assert ai_analysis.request_analysis(s).detected_items[0].quantity==1
    assert seen['client']['base_url']=='https://llm.rcd.clemson.edu/v1'
    assert seen['client']['api_key']==''  # Test fixture intentionally clears the real credential.
    assert seen['model']=='qwen3.8-27b-fp8'
    assert seen['response_format']['json_schema']['schema']==AnalysisResult.model_json_schema()
    assert seen['messages'][1]['content'][1]['image_url']['url'].startswith('data:image/png;base64,')

def test_actual_sdk_routes_only_to_clemson(client,monkeypatch):
    import json
    from openai import OpenAI
    from app.database import db,get
    p,sid=uploaded(client)
    with db() as c:s=get(c,'sheets',sid)
    monkeypatch.setenv('RCD_LLM_API_KEY','test-clemson-key')
    monkeypatch.setenv('OPENAI_API_KEY','unused-public-key')
    monkeypatch.setenv('OPENAI_BASE_URL','https://wrong-provider.invalid/v1')
    monkeypatch.setenv('OPENAI_MODEL','wrong-model')
    sent=[]
    def handle(request):
        assert str(request.url)=='https://llm.rcd.clemson.edu/v1/chat/completions'
        assert request.headers['authorization']=='Bearer test-clemson-key'
        body=json.loads(request.content)
        assert body['model']=='qwen3.8-27b-fp8'
        sent.append(body)
        return httpx.Response(200,json={'id':'test','object':'chat.completion','created':0,'model':body['model'],'choices':[{'index':0,'finish_reason':'stop','message':{'role':'assistant','content':json.dumps(result())}}]})
    def factory(**kwargs):
        return OpenAI(**kwargs,http_client=httpx.Client(transport=httpx.MockTransport(handle)))
    monkeypatch.setattr(ai_analysis,'OpenAI',factory)
    assert ai_analysis.request_analysis(s).detected_items[0].category=='door'
    assert len(sent)==1

@pytest.mark.parametrize('content,finish',[('not JSON','stop'),('{}','stop'),('', 'stop'),(None,'stop'),(AnalysisResult.model_validate(result()).model_dump_json(),'length')])
def test_invalid_chat_output_rejected(client,monkeypatch,content,finish):
    from types import SimpleNamespace
    from app.database import db,get
    p,sid=uploaded(client)
    with db() as c:s=get(c,'sheets',sid)
    class FakeClient:
        def __init__(self,**kwargs):self.chat=SimpleNamespace(completions=self)
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def create(self,**kwargs):return SimpleNamespace(choices=[SimpleNamespace(finish_reason=finish,message=SimpleNamespace(content=content))])
    monkeypatch.setattr(ai_analysis,'OpenAI',FakeClient)
    with pytest.raises(ValueError):ai_analysis.request_analysis(s)
