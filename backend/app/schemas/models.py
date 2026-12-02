from typing import Literal
from pydantic import BaseModel, Field, model_validator

Agent = Literal['plc', 'fbd', 'grafcet', 'document_qa', 'general']

class Decision(BaseModel):
    agent: Agent
    requires_rag: bool = False
    reason: str = ''
    confidence: float = Field(default=0.8, ge=0, le=1)

class DiagramNode(BaseModel):
    id: str
    type: str
    label: str
    inputs: list[str] = Field(default_factory=list)
    outputs: list[str] = Field(default_factory=list)

class DiagramEdge(BaseModel):
    source: str
    target: str
    source_port: str | None = None
    target_port: str | None = None
    condition: str | None = None

class Citation(BaseModel):
    document_id: str
    title: str
    page: int | None = None
    excerpt: str | None = None

class EngineeringResponse(BaseModel):
    response_type: Literal['text', 'plc', 'fbd', 'grafcet'] = 'text'
    answer: str
    used_rag: bool = False
    nodes: list[DiagramNode] = Field(default_factory=list)
    edges: list[DiagramEdge] = Field(default_factory=list)
    citations: list[Citation] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    agent: Agent = 'general'
    cached: bool = False

    @model_validator(mode='after')
    def valid_edges(self):
        ids = {n.id for n in self.nodes}
        if len(ids) != len(self.nodes):
            raise ValueError('Duplicate diagram node ID')
        for edge in self.edges:
            if edge.source not in ids or edge.target not in ids:
                raise ValueError('Diagram edge refers to a missing node')
        return self

class ChatRequest(BaseModel):
    query: str = Field(min_length=1, max_length=8000)
    tenant_id: str = Field(default='default', pattern=r'^[a-zA-Z0-9_-]{1,64}$')
    document_id: str | None = None

class DocumentRecord(BaseModel):
    id: str
    title: str
    status: Literal['accepted', 'rejected', 'review']
    reason: str
    chunks: int = 0
