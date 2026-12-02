import pytest
from app.ingestion.pipeline import classify, split_pages
from app.schemas.models import EngineeringResponse, DiagramNode, DiagramEdge
from app.cache.semantic import cache_key

def test_instrumentation_accepted():
    assert classify('Control Systems', [('This PLC system uses a pressure transmitter.',1)])[0] == 'accepted'

def test_irrelevant_rejected():
    assert classify('Payroll', [('Employee name and salary',1)])[0] == 'rejected'

def test_uncertain_review():
    assert classify('Instrumentation Spec', [('Completely unrelated content',1)])[0] == 'review'

def test_chunks_overlap():
    chunks = list(split_pages([('abc def ' * 300,1)], size=200, overlap=40))
    assert len(chunks) > 2 and all(p == 1 for _,p in chunks)

def test_diagram_rejects_missing_node():
    with pytest.raises(ValueError):
        EngineeringResponse(answer='diagram', nodes=[DiagramNode(id='x', type='step', label='x')], edges=[DiagramEdge(source='x', target='missing')])

def test_tenant_separation():
    assert cache_key('a','question',None) != cache_key('b','question',None)
