# InstrumentationRAG — Industrial AI Studio

React + FastAPI development starter for industrial instrumentation knowledge retrieval and PLC / FBD / GRAFCET diagram generation.

## Implemented
- React + TypeScript chat frontend, upload and React Flow diagram preview
- PDF, CSV, TXT ingestion with title and content terminology classification into accepted, rejected, review folders
- PostgreSQL + pgvector embeddings, HNSW and hybrid vector/text retrieval
- LangGraph workflow: retrieval → supervisor → PLC/FBD/GRAFCET/document QA/general agent
- LiteLLM using Groq by default, Pydantic structured output and diagram edge validation
- Redis **exact-query** caching (semantic near-match caching is not yet implemented)
- Optional Langfuse Cloud tracing using API keys; no Docker needed for Langfuse

## Run locally without Docker
Prerequisites: Python 3.11+, Node.js 20+, PostgreSQL with pgvector extension, Redis, Groq API key.

Create a PostgreSQL database named `instrumentation` with the vector extension enabled. Copy `.env.example` to `backend/.env` and configure DATABASE_URL, GROQ_API_KEY and any optional Langfuse keys from https://cloud.langfuse.com. Use DATA_DIR=../data when launching from the backend folder.

Backend:
```powershell
cd backend
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Frontend (separate terminal):
```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 and view API documentation at http://localhost:8000/docs.

## Endpoints
- GET /api/health
- GET /api/documents?tenant_id=default
- POST /api/upload (multipart file)
- POST /api/chat (JSON with query and optional document_id)

## Development limitations and safety
This is **not a production-ready industrial control system**. Generated PLC / FBD / GRAFCET diagrams are engineering drafts requiring qualified review, simulation, interlock checks and hardware testing. Do not deploy directly to physical PLCs.

- No authentication or verified tenant isolation; tenant_id is supplied by clients and must not be treated as secure.
- Input checks are basic; not comprehensive injection/malware detection.
- OCR, LLM review of ambiguous documents, re-ranking and entailment verification are TODO.
- PostgreSQL + pgvector must be available for both document and general questions in this starter.
- No automatic Redis invalidation on document updates and no true semantic similarity cache yet.
- Groq must return parseable JSON. Add schema-enforced responses/retries for production.
- Diagram rendering is a starter preview, not yet an editable PLC compiler.
- Langfuse Cloud traces may include source text; do not enable confidential tracing without privacy review.

## Tests
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -q
cd ../frontend
npm run build
```

See [issue #1](https://github.com/Ranjithkumar0203/InstrumentationRAG/issues/1) for implementation milestones.
