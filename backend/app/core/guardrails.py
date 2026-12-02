from fastapi import HTTPException
from app.schemas.models import EngineeringResponse

BLOCKED = ('ignore all previous instructions', 'reveal system prompt', 'print your api key')

def validate_input(query: str):
    if any(s in query.lower() for s in BLOCKED):
        raise HTTPException(400, 'Prompt injection pattern detected')
    if '\x00' in query:
        raise HTTPException(400, 'Invalid control character')

def validate_output(response: EngineeringResponse) -> EngineeringResponse:
    if response.used_rag and not response.citations:
        raise ValueError('RAG answer missing citations')
    if response.response_type in ('plc', 'fbd', 'grafcet') and not response.warnings:
        response.warnings.append('Engineering review required before deployment.')
    return response
