import csv
import re
import shutil
import uuid
from pathlib import Path
import fitz
from app.core.config import get_settings
from app.db.storage import save_document
from app.rag.embeddings import embed_texts

TERMS = {
    'instrumentation', 'instrument', 'transmitter', 'sensor', 'actuator', 'control valve',
    'process control', 'plc', 'scada', 'dcs', 'grafcet', 'gracefet', 'fbd',
    'ladder logic', 'p&id', 'pid controller', 'calibration', 'flow meter',
    'pressure', 'temperature control', 'level control', 'automation', 'interlock',
    'function block', 'industrial control', 'hmi', 'motor control'
}
ALLOWED = {'.pdf', '.csv', '.txt'}

def extract(path: Path) -> list[tuple[str, int | None]]:
    if path.suffix.lower() == '.pdf':
        with fitz.open(path) as pdf:
            return [(page.get_text(), i+1) for i,page in enumerate(pdf) if page.get_text().strip()]
    if path.suffix.lower() == '.csv':
        with path.open(newline='', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            return [(' | '.join(f'{k}: {v}' for k,v in row.items()),i+1) for i,row in enumerate(reader)]
    return [(path.read_text(encoding='utf-8-sig'), None)]

def classify(title: str, pages: list[tuple[str,int|None]]) -> tuple[str,str]:
    title_hit = any(term in title.lower() for term in TERMS)
    body = ' '.join(text for text,_ in pages)[:12000].lower()
    hits = sorted(term for term in TERMS if re.search(r'(?<!\w)' + re.escape(term) + r'(?!\w)', body))
    if len(hits) >= 2 or (title_hit and hits):
        return 'accepted', 'Instrumentation evidence: ' + ', '.join(hits[:12])
    if title_hit or hits:
        return 'review', 'Potential instrumentation content; manual review recommended'
    return 'rejected', 'No instrumentation terminology detected in title or extracted text'

def split_pages(pages: list[tuple[str,int|None]], size: int=1100, overlap: int=180):
    for page,number in pages:
        text = re.sub(r'\s+', ' ',page).strip()
        start = 0
        while start < len(text):
            end = min(start + size,len(text))
            if end < len(text):
                boundary = text.rfind(' ',start+size//2,end)
                if boundary > start: end = boundary
            yield text[start:end],number
            if end == len(text): break
            start = max(start+1,end-overlap)

def ingest(path: Path, tenant: str = 'default'):
    settings = get_settings()
    if path.suffix.lower() not in ALLOWED:
        raise ValueError('Only PDF, CSV and TXT uploads are allowed')
    if path.stat().st_size > settings.max_upload_mb * 1024 * 1024:
        raise ValueError('File exceeds configured upload size')
    pages = extract(path)
    status,reason = classify(path.stem,pages)
    target = settings.data_dir / status
    target.mkdir(parents=True,exist_ok=True)
    dest = target / f'{uuid.uuid4().hex}_{path.name}'
    shutil.move(str(path),str(dest))
    parts = list(split_pages(pages)) if status == 'accepted' else []
    vectors = embed_texts([text for text,_ in parts]) if parts else []
    saved = save_document(path.name,str(dest),tenant,status,reason,
                          [(text,page,vec) for (text,page),vec in zip(parts,vectors)])
    return {'id':saved,'title':path.name,'status':status,'reason':reason,'chunks':len(parts)}
