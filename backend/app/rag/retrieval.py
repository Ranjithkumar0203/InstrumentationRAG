from app.core.config import get_settings
from app.db.storage import search_chunks
from app.rag.embeddings import embed_texts
from app.schemas.models import Citation

def retrieve(query: str, tenant: str, doc_id: str | None = None):
    s = get_settings()
    vector = embed_texts([query])[0]
    results = search_chunks(tenant, vector, query, s.retrieval_limit, doc_id)
    relevant = [r for r in results if float(r['similarity']) >= s.retrieval_threshold or float(r['keyword_score']) > 0.05]
    citations = [Citation(document_id=r['document_id'], title=r['title'], page=r['page'], excerpt=r['content'][:180]) for r in relevant]
    context = '\n\n'.join(f"[SOURCE {i+1}: {r['title']}, page {r['page']}]\n{r['content']}" for i,r in enumerate(relevant))
    return context, citations
