"""Opt-in real API check, using only the synthetic sample page. Never prints secrets."""
import json
import os
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from app import config
from app.database import init_db,db,get
from app.services.demo_data import seed_demo
from app.services.ai_analysis import request_analysis,llm_client

if __name__=='__main__':
    # Qwen may return Unicode; Windows terminals can otherwise fail before the image test.
    if hasattr(sys.stdout,'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    if not config.api_key():
        print('Live check skipped: no API key configured.');sys.exit(2)
    init_db();seed_demo()
    with db() as c:sheet=get(c,'sheets','example-a101')
    try:
        with llm_client() as client:
            reply=client.chat.completions.create(model=config.MODEL,messages=[{'role':'user','content':'Hello! Respond with a short confirmation that the API is working.'}],max_tokens=512)
        if not reply.choices or not reply.choices[0].message.content:
            raise ValueError('No confirmation text generated.')
        print(f'CONNECTION_PASSED endpoint={config.LLM_BASE_URL}; model={config.MODEL}')
        print('Confirmation: '+reply.choices[0].message.content)
        result=request_analysis(sheet)
        folder=config.ROOT/'test-results';folder.mkdir(exist_ok=True)
        (folder/'live-ai-result.json').write_text(json.dumps(result.model_dump(),indent=2),encoding='utf-8')
        print(f'LIVE_AI_OK model={config.MODEL}; {len(result.detected_items)} schema-validated candidates. Synthetic example page only. No production records modified.')
    except Exception as exc:
        # SDK exceptions can contain HTTP request details; report only safe fields.
        print(f'LIVE_AI_FAILED type={type(exc).__name__}; status={getattr(exc,"status_code","unavailable")}. No production records modified.')
        response=getattr(exc,'response',None)
        if response is not None:
            try:
                error=response.json().get('error',{})
                message=error.get('message','') if isinstance(error,dict) else ''
                print('Service error: '+str(message).replace(config.api_key(),'[REDACTED]')[:800])
            except (ValueError,AttributeError):
                pass
        sys.exit(1)
