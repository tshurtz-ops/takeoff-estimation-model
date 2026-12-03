import csv
import io
import json
from pathlib import Path
import pymupdf as fitz
import pytest
from openpyxl import load_workbook
from app import config
from app.database import db,get,all_records,init_db,put

def new_project(client):
    r=client.post('/api/projects',json={'name':'Test residence','description':'Integration test'})
    assert r.status_code==201
    return r.json()

def pdf_bytes(pages=2):
    d=fitz.open()
    for _ in range(pages):
        p=d.new_page(width=1000,height=500);p.insert_text((40,40),'TEST PLAN 10 ft')
    content=d.tobytes();d.close();return content

def upload(client,pid,pages=2):
    r=client.post(f'/api/projects/{pid}/drawings',files={'file':('floor.pdf',pdf_bytes(pages),'application/pdf')})
    assert r.status_code==201,r.text
    return r.json()

def test_project_lifecycle(client):
    p=new_project(client)
    assert client.get(f"/api/projects/{p['id']}").json()['name']=='Test residence'
    assert client.patch(f"/api/projects/{p['id']}",json={'name':'Renamed'}).json()['name']=='Renamed'
    assert client.post('/api/projects',json={'name':'   '}).status_code==422
    assert client.get('/api/projects/missing').status_code==404
    assert client.delete(f"/api/projects/{p['id']}").status_code==204
    assert client.get(f"/api/projects/{p['id']}").status_code==404
    assert client.delete('/api/projects/example').status_code==409

def test_demo_fixture_and_linked_geometry(client):
    p=client.get('/api/projects/example').json()
    fixture=json.loads((config.ROOT/'sample_data/expected_results/takeoff.json').read_text(encoding='utf-8'))
    assert len(p['items'])==23
    assert all(i['geometry'] for i in p['items'])
    for i in p['items']:assert i['quantity']==pytest.approx(fixture[i['id']]['quantity'])
    areas=[i['quantity'] for i in p['items'] if i['category']=='flooring']
    assert sum(areas)==pytest.approx(1200,abs=.001)
    assert client.get('/api/sheets/example-a101/preview').headers['content-type']=='image/png'
    assert client.get('/api/sheets/example-a101/pdf').content.startswith(b'%PDF-')

def test_pdf_upload_validation(client,monkeypatch):
    p=new_project(client)
    p=upload(client,p['id'])
    assert len(p['sheets'])==2 and len(p['items'])==0
    for s in p['sheets']:
        assert client.get(f"/api/sheets/{s['id']}/preview").content.startswith(b'\x89PNG')
    for name,body,code in [('bad.txt',b'nope',415),('bad.pdf',b'not pdf',422),('broken.pdf',b'%PDF-garbage',422)]:
        assert client.post(f"/api/projects/{p['id']}/drawings",files={'file':(name,body)}).status_code==code
    monkeypatch.setattr(config,'MAX_BYTES',10)
    assert client.post(f"/api/projects/{p['id']}/drawings",files={'file':('big.pdf',pdf_bytes())}).status_code==413
    assert len(client.get(f"/api/projects/{p['id']}").json()['sheets'])==2

def test_calibration_measurement_recalculation_and_override(client):
    p=upload(client,new_project(client)['id'],1);sid=p['sheets'][0]['id']
    cal={'start':{'x':0,'y':0},'end':{'x':1,'y':0},'distance':10,'unit':'ft'}
    payload={'sheet_id':sid,'material_name':'Traced wall','category':'wall','unit':'LF','measurement':'length','geometry':{'type':'line','points':[{'x':0,'y':0},{'x':1,'y':0}]}}
    assert client.post(f"/api/projects/{p['id']}/takeoff",json=payload).status_code==422
    assert client.post(f'/api/sheets/{sid}/calibration',json=cal).status_code==200
    r=client.post(f"/api/projects/{p['id']}/takeoff",json=payload);assert r.status_code==201
    item=r.json();assert item['quantity']==10
    bad={**cal,'end':cal['start']};assert client.post(f'/api/sheets/{sid}/calibration',json=bad).status_code==422
    p=client.post(f'/api/sheets/{sid}/calibration',json={**cal,'distance':20}).json()
    assert p['items'][0]['quantity']==20 and p['items'][0]['review_status']=='Needs Review'
    client.patch(f"/api/takeoff/{item['id']}",json={'quantity':17})
    p=client.post(f'/api/sheets/{sid}/calibration',json={**cal,'distance':30}).json()
    assert p['items'][0]['quantity']==17
    assert p['items'][0]['source_type']=='human_modified'

def test_current_edits_export_and_review_flags(client):
    p=client.get('/api/projects/example').json();i=next(i for i in p['items'] if i['material_name'].startswith('Interior doors'))
    r=client.patch(f"/api/takeoff/{i['id']}",json={'quantity':7,'unit_price':200,'waste_percent':10,'review_status':'Needs Review'})
    assert r.json()['extended_cost']==1540
    assert client.patch(f"/api/takeoff/{i['id']}",json={'quantity':-1}).status_code==422
    assert client.patch(f"/api/takeoff/{i['id']}",json={'quantity':'NaN'}).status_code==422
    assert client.get('/api/projects/example').json()['items'][10]['quantity']==7
    wb=load_workbook(io.BytesIO(client.get('/api/projects/example/export/xlsx').content))
    assert wb.sheetnames==['Project Summary','Material Takeoff','Review Flags','Assumptions','Room Quantities','Consolidated Materials']
    row=next(r for r in wb['Material Takeoff'].iter_rows(min_row=2,values_only=True) if r[0]==i['id'])
    assert row[3]==7 and row[5]==200 and row[6].startswith('=IF(') and row[8]=='Needs Review'
    assert any(r[0]==i['id'] for r in wb['Review Flags'].iter_rows(min_row=2,values_only=True))
    assert wb['Material Takeoff'].freeze_panes=='A2'
    csv_text=client.get('/api/projects/example/export/csv').text.lstrip('\ufeff')
    assert next(r for r in csv.DictReader(io.StringIO(csv_text)) if r['Item ID']==i['id'])['Quantity']=='7.0'
    assert client.post('/api/demo/reset').json()['items'][10]['quantity']==6

def test_derived_assumptions_and_parent_edits(client):
    p=client.get('/api/projects/example').json();dry=next(i for i in p['items'] if i['category']=='drywall')
    assert client.patch(f"/api/takeoff/{dry['id']}",json={'wall_height':9,'opening_deduction':20}).json()['quantity']==700
    client.patch(f"/api/takeoff/{dry['parent_id']}",json={'quantity':50})
    p=client.get('/api/projects/example').json();dry=next(i for i in p['items'] if i['category']=='drywall')
    assert dry['quantity']==880
    assert client.delete(f"/api/takeoff/{dry['parent_id']}").status_code==409

def test_missing_key_safe_failure(client):
    p=upload(client,new_project(client)['id'],1);sid=p['sheets'][0]['id']
    assert client.get('/api/config/status').json()['ai_configured'] is False
    assert client.post(f'/api/sheets/{sid}/analyze').status_code==503
    assert len(client.get('/api/projects/example').json()['items'])==23
    assert len(client.get(f"/api/projects/{p['id']}").json()['sheets'])==1

def test_foreign_keys_and_recovery(client):
    import sqlite3
    with db() as c:
        assert c.execute('PRAGMA foreign_keys').fetchone()[0]==1
        put(c,'jobs',{'id':'interrupted','sheet_id':'example-a101','status':'running'})
    init_db()
    with db() as c: assert get(c,'jobs','interrupted')['status']=='failed'

def test_formula_injection_and_origin(client):
    p=client.get('/api/projects/example').json()
    client.patch('/api/takeoff/'+p['items'][0]['id'],json={'material_name':'=1+1'})
    wb=load_workbook(io.BytesIO(client.get('/api/projects/example/export/xlsx').content))
    assert wb['Material Takeoff']['B2'].data_type!='f'
    assert client.post('/api/projects',json={'name':'Blocked'},headers={'Origin':'https://evil.test'}).status_code==403
