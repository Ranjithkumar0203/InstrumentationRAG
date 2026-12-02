import json
import uuid
from sqlalchemy import create_engine,text,MetaData,Table,Column,String,Text,Integer,DateTime,ForeignKey,func
from sqlalchemy.engine import Engine
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects.postgresql import JSONB
from app.core.config import get_settings

metadata = MetaData()
documents = Table('documents',metadata,
    Column('id',String(36),primary_key=True),Column('tenant_id',String(64),nullable=False,index=True),
    Column('title',Text,nullable=False),Column('file_path',Text,nullable=False),
    Column('status',String(16),nullable=False),Column('reason',Text,nullable=False),
    Column('version',Integer,nullable=False,server_default='1'),
    Column('created_at',DateTime(timezone=True),server_default=func.now()))
chunks = Table('document_chunks',metadata,
    Column('id',String(36),primary_key=True),
    Column('document_id',String(36),ForeignKey('documents.id',ondelete='CASCADE')),
    Column('tenant_id',String(64),nullable=False,index=True),
    Column('content',Text,nullable=False),Column('page',Integer),
    Column('embedding',Vector(get_settings().embedding_dim)),
    Column('metadata',JSONB,nullable=False,server_default='{}'))
_engine = None

def engine() -> Engine:
    global _engine
    if _engine is None:
        _engine = create_engine(get_settings().database_url,pool_pre_ping=True)
    return _engine

def initialize():
    with engine().begin() as c:
        c.execute(text('CREATE EXTENSION IF NOT EXISTS vector'))
    metadata.create_all(engine())
    with engine().begin() as c:
        c.execute(text('CREATE INDEX IF NOT EXISTS chunks_embedding_hnsw ON document_chunks USING hnsw (embedding vector_cosine_ops)'))
        c.execute(text("CREATE INDEX IF NOT EXISTS chunks_search_gin ON document_chunks USING gin (to_tsvector('english', content))"))

def save_document(title: str,path: str,tenant: str,status: str,reason: str,
                  parts: list[tuple[str,int | None,list[float]]]) -> str:
    doc_id = str(uuid.uuid4())
    with engine().begin() as c:
        c.execute(documents.insert().values(id=doc_id,tenant_id=tenant,title=title,file_path=path,status=status,reason=reason))
        if parts:
            c.execute(chunks.insert(),[dict(id=str(uuid.uuid4()),document_id=doc_id,tenant_id=tenant,content=t,page=p,embedding=e,metadata={}) for t,p,e in parts])
    return doc_id

def list_documents(tenant: str):
    with engine().connect() as c:
        rows = c.execute(text('''SELECT d.id, d.title, d.status, d.reason, count(c.id) AS chunks
        FROM documents d LEFT JOIN document_chunks c ON c.document_id=d.id
        WHERE d.tenant_id=:tenant GROUP BY d.id ORDER BY d.created_at DESC'''),{'tenant':tenant}).mappings().all()
    return [dict(row) for row in rows]

def search_chunks(tenant: str,vector: list[float],query: str,limit: int,document_id: str | None=None):
    sql = text('''SELECT d.id AS document_id, d.title, c.content, c.page,
       (1 - (c.embedding <=> CAST(:v AS vector))) AS similarity,
       ts_rank_cd(to_tsvector('english', c.content), plainto_tsquery('english', :q)) AS keyword_score
       FROM document_chunks c JOIN documents d ON c.document_id=d.id
       WHERE c.tenant_id=:tenant AND d.tenant_id=:tenant AND d.status='accepted'
       AND (:doc_id IS NULL OR d.id=:doc_id)
       ORDER BY (0.8 * (1 - (c.embedding <=> CAST(:v AS vector))) +
       0.2 * LEAST(ts_rank_cd(to_tsvector('english', c.content), plainto_tsquery('english', :q)), 1)) DESC
       LIMIT :n''')
    with engine().connect() as c:
        results = c.execute(sql,{'v':json.dumps(vector),'q':query,'tenant':tenant,'doc_id':document_id,'n':limit}).mappings().all()
    return [dict(row) for row in results]
