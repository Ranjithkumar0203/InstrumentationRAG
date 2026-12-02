import logging
import uuid
from pathlib import Path
from functools import lru_cache
from fastapi import FastAPI,UploadFile,File,Form,HTTPException
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import get_settings
from app.core.guardrails import validate_input,validate_output
from app.graph.workflow import build_graph
from app.schemas.models import ChatRequest,EngineeringResponse
from app.cache import semantic
from app.db.storage import initialize,list_documents
from app.ingestion.pipeline import ingest,ALLOWED

logger=logging.getLogger(__name__)
settings=get_settings()
app=FastAPI(title='Instrumentation RAG API',version='0.1.0')
app.add_middleware(CORSMiddleware,allow_origins=settings.cors_origins.split(','),allow_credentials=False,allow_methods=['GET','POST'],allow_headers=['*'])

@lru_cache(maxsize=1)
def workflow():
    return build_graph()

@app.on_event('startup')
def startup():
    for folder in ('incoming','accepted','rejected','review'):
        (settings.data_dir/folder).mkdir(parents=True,exist_ok=True)
    initialize()

@app.get('/api/health')
def health():
    return {'status':'ok'}

@app.get('/api/documents')
def documents(tenant_id: str='default'):
    return list_documents(tenant_id)

@app.post('/api/upload')
async def upload(file: UploadFile=File(...),tenant_id: str=Form('default')):
    if not tenant_id.replace('_','').replace('-','').isalnum() or len(tenant_id)>64:
        raise HTTPException(400,'Invalid tenant identifier')
    name=Path(file.filename or '').name
    if not name or Path(name).suffix.lower() not in ALLOWED:
        raise HTTPException(400,'Only .pdf, .csv and .txt are allowed')
    temp=settings.data_dir/'incoming'/f'{uuid.uuid4().hex}_{name}'
    count=0
    try:
        with temp.open('wb') as out:
            while chunk:=await file.read(1024*1024):
                count+=len(chunk)
                if count>settings.max_upload_mb*1024*1024:
                    raise HTTPException(413,'File too large')
                out.write(chunk)
        return ingest(temp,tenant_id)
    except ValueError as e:
        raise HTTPException(422,str(e)) from e
    finally:
        temp.unlink(missing_ok=True)

@app.post('/api/chat',response_model=EngineeringResponse)
def chat(body: ChatRequest):
    validate_input(body.query)
    saved=semantic.get(body.tenant_id,body.query,body.document_id)
    if saved:
        result=EngineeringResponse.model_validate(saved)
        result.cached=True
        return validate_output(result)
    try:
        config={}
        if settings.langfuse_public_key and settings.langfuse_secret_key:
            from langfuse.langchain import CallbackHandler
            config={'callbacks':[CallbackHandler()]}
        state=workflow().invoke(body.model_dump(),config=config)
        result=validate_output(state['response'])
        semantic.put(body.tenant_id,body.query,body.document_id,result.model_dump())
        return result
    except Exception:
        logger.exception('Chat execution failed')
        raise HTTPException(503,'Inference or retrieval unavailable. Verify database and LLM credentials.')
