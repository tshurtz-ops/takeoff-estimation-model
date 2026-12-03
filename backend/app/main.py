import logging
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, HTTPException, UploadFile, File, BackgroundTasks, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from . import config
from .database import init_db, db, get, put, all_records, uid, now
from .schemas import ProjectCreate, ProjectPatch, ItemCreate, ItemPatch, Calibration
from .services.demo_data import seed_demo
from .services.pdf_processing import inspect_pdf, preview
from .services.estimating import estimate, priced, update_children
from .services.measurement import calibrate, measure
from .services.excel_export import workbook, csv_export
from .services.pricing import apply_reference
from .services.quantities import recalculate
from .services.ai_analysis import run_analysis

MISSING_KEY='AI analysis is not configured. Add RCD_LLM_API_KEY in backend/.env to analyze new drawings with Clemson AI. The example project and manual takeoff tools remain available.'

@asynccontextmanager
async def lifespan(app):
    init_db();seed_demo()
    with db() as c:
        for item in all_records(c, 'items'):
            if item.get('original_ai') and 'pricing_status' not in item and not item['unit_price']:
                previous = item.copy()
                apply_reference(item)
                if item['quantity'] and item['unit'] != previous['unit']:
                    item = dict(previous, pricing_status='Pricing Required')
                put(c, 'items', item)
    yield

app=FastAPI(title='Tiger Construction',version='1.0.0',lifespan=lifespan)
app.add_middleware(CORSMiddleware,allow_origins=['http://localhost:5173','http://127.0.0.1:5173','http://localhost:8000','http://127.0.0.1:8000'],allow_methods=['GET','POST','PATCH','DELETE'],allow_headers=['Content-Type'])

@app.middleware('http')
async def local_mutations(request: Request,call_next):
    if request.method not in ('GET','HEAD','OPTIONS'):
        origin=request.headers.get('origin')
        if origin and origin not in ('http://localhost:5173','http://127.0.0.1:5173','http://localhost:8000','http://127.0.0.1:8000'):
            return JSONResponse(status_code=403,content={'detail':'Only the local application can modify data.'})
    return await call_next(request)

@app.exception_handler(RequestValidationError)
async def validation_error(request,exc):
    messages=['.'.join(str(x) for x in e['loc'][1:])+': '+e['msg'] for e in exc.errors()]
    return JSONResponse(status_code=422,content={'detail':'; '.join(messages)})

@app.exception_handler(Exception)
async def unexpected_error(request,exc):
    logging.getLogger('tiger').error('Request failed: %s %s (%s)',request.method,request.url.path,type(exc).__name__)
    return JSONResponse(status_code=500,content={'detail':'The request could not be completed. Your saved data is preserved. Check the backend terminal.'})

def require(c,table,id):
    data=get(c,table,id)
    if data is None: raise HTTPException(404,'Resource not found.')
    return data

def touch(c,id):
    project=require(c,'projects',id);project['updated_at']=now();put(c,'projects',project)

def bundle(c,id):
    project=require(c,'projects',id)
    sheets=all_records(c,'sheets','project_id',id)
    items=all_records(c,'items','project_id',id)
    return {**project,'sheets':[{k:v for k,v in s.items() if k not in ('pdf_path','embedded_text')} for s in sheets],'items':[priced(i) for i in items],'estimate':estimate(project,items)}

@app.get('/api/health')
def health(): return {'status':'ok','app':'Tiger Construction'}

@app.get('/api/config/status')
def status(): return {'ai_configured':bool(config.api_key()),'model':config.MODEL,'base_url':config.LLM_BASE_URL,'message':'Clemson AI is configured; authentication and model access are checked on analysis. Clemson campus network or VPN is required.' if config.api_key() else MISSING_KEY,'max_upload_mb':config.MAX_BYTES//1024//1024}

@app.get('/api/projects')
def projects():
    with db() as c:
        return [bundle(c,p['id']) for p in sorted(all_records(c,'projects'),key=lambda p:p['updated_at'],reverse=True)]

@app.post('/api/projects',status_code=201)
def create_project(value:ProjectCreate):
    if not value.name.strip(): raise HTTPException(422,'Project name cannot be blank.')
    p={**value.model_dump(),'name':value.name.strip(),'id':uid(),'is_example':False,'contingency_percent':0,'created_at':now(),'updated_at':now()}
    with db() as c: put(c,'projects',p);return bundle(c,p['id'])

@app.get('/api/projects/{id}')
def project(id:str):
    with db() as c: return bundle(c,id)

@app.patch('/api/projects/{id}')
def patch_project(id:str,value:ProjectPatch):
    changes=value.model_dump(exclude_none=True)
    if 'name' in changes and not changes['name'].strip(): raise HTTPException(422,'Project name cannot be blank.')
    with db() as c:
        p=require(c,'projects',id);p.update(changes,updated_at=now());put(c,'projects',p);return bundle(c,id)

@app.delete('/api/projects/{id}',status_code=204)
def delete_project(id:str):
    with db() as c:
        p=require(c,'projects',id)
        if p.get('is_example'): raise HTTPException(409,'The example project is always available. Use Reset Example in Settings.')
        c.execute('DELETE FROM projects WHERE id=?',(id,))
    # Retain files for recoverability; IDs cannot be reused. Document this behavior.

@app.post('/api/projects/{id}/drawings',status_code=201)
def upload(id:str,file:UploadFile=File(...)):
    with db() as c:
        p=require(c,'projects',id)
        if p.get('is_example'): raise HTTPException(409,'Create a separate project to upload your own drawing.')
    if not file.filename or Path(file.filename).suffix.lower()!='.pdf': raise HTTPException(415,'Only PDF files are supported.')
    folder=config.DATA_DIR/id;folder.mkdir(parents=True,exist_ok=True)
    path=folder/(uid()+'.pdf')
    try:
        total=0
        with path.open('wb') as out:
            while chunk:=file.file.read(1024*1024):
                total+=len(chunk)
                if total>config.MAX_BYTES: raise HTTPException(413,f'PDF exceeds the {config.MAX_BYTES//1024//1024} MB limit.')
                out.write(chunk)
        with path.open('rb') as header:
            if header.read(5)!=b'%PDF-': raise ValueError('This file does not have a valid PDF header.')
        pages=inspect_pdf(path)
        with db() as c:
            for index,page in enumerate(pages):
                sheet={'id':uid(),'project_id':id,**page,'pdf_path':str(path),'filename':Path(file.filename.replace('\\','/')).name,'label':f'{Path(file.filename.replace(chr(92),chr(47))).stem[:60]} · Page {index+1}','calibration':None,'analysis_status':'ready'}
                if index==0: preview(sheet)
                put(c,'sheets',sheet)
            touch(c,id)
            return bundle(c,id)
    except (HTTPException,ValueError) as exc:
        path.unlink(missing_ok=True)
        if isinstance(exc,HTTPException): raise
        raise HTTPException(422,str(exc)) from exc
    finally:
        file.file.close()

@app.get('/api/projects/{id}/sheets')
def sheets(id:str):
    with db() as c: return bundle(c,id)['sheets']

@app.get('/api/sheets/{id}/preview')
def sheet_preview(id:str):
    with db() as c: s=require(c,'sheets',id)
    return FileResponse(preview(s),media_type='image/png')

@app.get('/api/sheets/{id}/pdf')
def sheet_pdf(id:str):
    with db() as c: s=require(c,'sheets',id)
    return FileResponse(s['pdf_path'],media_type='application/pdf',filename=s['filename'])

@app.get('/api/projects/{id}/takeoff')
def takeoff(id:str):
    with db() as c: return bundle(c,id)['items']

@app.post('/api/projects/{id}/takeoff',status_code=201)
def add_item(id:str,value:ItemCreate):
    with db() as c:
        require(c,'projects',id);s=require(c,'sheets',value.sheet_id)
        if s['project_id']!=id: raise HTTPException(422,'Sheet does not belong to this project.')
        if not value.material_name.strip(): raise HTTPException(422,'Material name cannot be blank.')
        item={**value.model_dump(),'id':uid(),'project_id':id,'source_type':'manual','confidence':None,'review_status':'Needs Review','created_at':now(),'updated_at':now()}
        if value.measurement:
            kind='line' if value.measurement=='length' else 'polygon'
            if not item['geometry'] or item['geometry']['type']!=kind: raise HTTPException(422,f'{value.measurement} requires {kind} geometry.')
            if value.unit!=('LF' if kind=='line' else 'SF'): raise HTTPException(422,'Measurement unit is incompatible with geometry.')
            if not s['calibration']: raise HTTPException(422,'Scale not calibrated. Calibrate this sheet before measuring.')
            try: item['quantity']=measure(item,s)
            except ValueError as exc: raise HTTPException(422,str(exc)) from exc
            item['source_type']='manual_measurement'
        if 'unit_price' not in value.model_fields_set:
            candidate = item.copy()
            apply_reference(candidate)
            if candidate['unit'] == item['unit']:
                item = candidate
            else:
                item['pricing_status'] = 'Pricing Required'
        put(c,'items',item);touch(c,id);return priced(item)

@app.patch('/api/takeoff/{id}')
def patch_item(id:str,value:ItemPatch):
    changes=value.model_dump(exclude_none=True)
    with db() as c:
        item=require(c,'items',id)
        if 'material_name' in changes and not changes['material_name'].strip(): raise HTTPException(422,'Material name cannot be blank.')
        if 'unit_price' in changes:
            item.update(pricing_status='Manual', pricing_basis='User-entered material rate.', pricing_source=None, pricing_version=None)
        if 'quantity' in changes and changes['quantity']!=item['quantity']:
            item.setdefault('original_quantity',item['quantity'])
            item.update(measurement=None,source_type='human_modified',review_status='Reviewed')
        inputs = changes.pop("calculation_inputs", None)
        method = changes.pop("calculation_method",None)
        if method and inputs is None:
            inputs = item.get("calculation",{}).get("inputs",{})
        if inputs is not None:
            if not item.get("calculation"): raise HTTPException(422,"No calculation inputs on this item.")
            if method:
                item["calculation"]["method"]=method
            item["calculation"]["inputs"]=inputs
            old_unit=item["unit"]
            recalculate(item)
            if old_unit!=item["unit"] and item.get("pricing_status")=="Manual":
                item["pricing_status"]="Pricing Required"
            item["review_status"]="Needs Review"
        elif "quantity" in changes and item.get("calculation"):
            item["calculation"]["status"]="Manual quantity override"
        item.update(changes,updated_at=now())
        if ("material_name" in changes or inputs is not None) and item.get("calculation") and item.get("pricing_status")!="Manual":
            apply_reference(item)
        if 'geometry' in changes and item.get('measurement') in ('length','area'):
            s=require(c,'sheets',item['sheet_id'])
            expected='line' if item['measurement']=='length' else 'polygon'
            if item['geometry']['type']!=expected: raise HTTPException(422,'Geometry type is incompatible with this measurement.')
            try: item['quantity']=measure(item,s)
            except ValueError as exc: raise HTTPException(422,str(exc)) from exc
            item['review_status']='Needs Review'
        if 'geometry' in changes and item['source_type']=='ai_candidate':
            item['source_type']='human_located';item['review_status']='Needs Review'
        if item.get('measurement') in ('drywall','framing'):
            put(c,'items',item)
            parent=require(c,'items',item['parent_id']);update_children(c,parent)
            item=require(c,'items',id)
            if 'review_status' in changes: item['review_status']=changes['review_status']
        put(c,'items',item)
        if any(k in changes for k in ('quantity','geometry')): update_children(c,item)
        touch(c,item['project_id']);return priced(item)

@app.delete('/api/takeoff/{id}',status_code=204)
def delete_item(id:str):
    with db() as c:
        item=require(c,'items',id)
        children=[i for i in all_records(c,'items','project_id',item['project_id']) if i.get('parent_id')==id]
        if children: raise HTTPException(409,'This wall has derived materials. Delete the derived items before deleting their source wall.')
        c.execute('DELETE FROM items WHERE id=?',(id,));touch(c,item['project_id'])

@app.post('/api/sheets/{id}/calibration')
def save_calibration(id:str,value:Calibration):
    with db() as c:
        s=require(c,'sheets',id)
        try: s['calibration']=calibrate(value,s['width'],s['height'])
        except ValueError as exc: raise HTTPException(422,str(exc)) from exc
        put(c,'sheets',s)
        for i in all_records(c,'items','sheet_id',id):
            if i.get('measurement') in ('length','area'):
                i.update(quantity=measure(i,s),review_status='Needs Review',updated_at=now());put(c,'items',i);update_children(c,i)
        touch(c,s['project_id']);return bundle(c,s['project_id'])

@app.post('/api/sheets/{id}/analyze',status_code=202)
def analyze(id:str,tasks:BackgroundTasks):
    with db() as c:
        s=require(c,'sheets',id)
        if s['project_id']=='example': raise HTTPException(409,'Upload a drawing in a separate project for live AI analysis. This example is prevalidated demo data.')
        if not config.api_key(): raise HTTPException(503,MISSING_KEY)
        if s['analysis_status']=='running': raise HTTPException(409,'An analysis is already running on this sheet.')
        job={'id':uid(),'sheet_id':id,'status':'queued','model':config.MODEL,'started_at':now(),'error':None}
        s['analysis_status']='running';put(c,'sheets',s);put(c,'jobs',job)
    tasks.add_task(run_analysis,job['id'])
    return job

@app.get('/api/analysis/{id}')
def analysis_job(id:str):
    with db() as c: return require(c,'jobs',id)

@app.get('/api/sheets/{id}/analysis')
def sheet_jobs(id:str):
    with db() as c:
        require(c,'sheets',id)
        return all_records(c,'jobs','sheet_id',id)

@app.get('/api/projects/{id}/estimate')
def project_estimate(id:str):
    with db() as c: return bundle(c,id)['estimate']

@app.get('/api/projects/{id}/export/{format}')
def export(id:str,format:str):
    if format not in ('xlsx','csv'): raise HTTPException(404,'Use xlsx or csv export.')
    with db() as c:
        p=require(c,'projects',id);items=all_records(c,'items','project_id',id);sheets=all_records(c,'sheets','project_id',id)
    if format=='xlsx':
        data=workbook(p,items,sheets);mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    else:
        data=csv_export(items,sheets);mime='text/csv; charset=utf-8'
    folder=config.DATA_DIR/id/'exports';folder.mkdir(parents=True,exist_ok=True)
    path=folder/f'tiger-material-takeoff.{format}'
    path.write_bytes(data if isinstance(data,bytes) else data.encode('utf-8'))
    return Response(data,media_type=mime,headers={'Content-Disposition':f'attachment; filename="tiger-material-takeoff.{format}"'})

@app.post('/api/demo/reset')
def reset():
    seed_demo(force=True)
    with db() as c: return bundle(c,'example')

# A built frontend is also served by FastAPI: one server is sufficient for an offline demo.
dist=config.ROOT/'frontend'/'dist'
if dist.exists():
    app.mount('/',StaticFiles(directory=dist,html=True),name='frontend')
