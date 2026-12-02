from typing import TypedDict
from langgraph.graph import StateGraph,START,END
from app.agents.llm import decide,generate
from app.rag.retrieval import retrieve
from app.schemas.models import EngineeringResponse,Decision

class WorkflowState(TypedDict,total=False):
    query: str
    tenant_id: str
    document_id: str | None
    context: str
    citations: list
    decision: Decision
    response: EngineeringResponse

def retrieve_node(state: WorkflowState):
    context,citations=retrieve(state['query'],state['tenant_id'],state.get('document_id'))
    return {'context':context,'citations':citations}

def supervisor_node(state: WorkflowState):
    return {'decision':decide(state['query'],bool(state.get('context')))}

def route(state: WorkflowState):
    return state['decision'].agent

def specialist(agent: str):
    def node(state: WorkflowState):
        decision=state['decision']
        is_doc_specific=bool(state.get('document_id')) or any(p in state['query'].lower() for p in ('uploaded','my document','my pdf'))
        if is_doc_specific and not state.get('context') and agent == 'document_qa':
            return {'response':EngineeringResponse(answer='No relevant content was found in approved uploaded documents. I cannot provide a document-grounded answer.',agent='document_qa',warnings=['No matching indexed evidence.'])}
        context=state.get('context','') if decision.requires_rag or is_doc_specific else ''
        return {'response':generate(state['query'],agent,context,state.get('citations',[]) if context else [])}
    return node

def build_graph():
    g=StateGraph(WorkflowState)
    g.add_node('retrieval',retrieve_node)
    g.add_node('supervisor',supervisor_node)
    g.add_edge(START,'retrieval')
    g.add_edge('retrieval','supervisor')
    for agent in ('plc','fbd','grafcet','document_qa','general'):
        g.add_node(agent,specialist(agent))
        g.add_edge(agent,END)
    g.add_conditional_edges('supervisor',route,{name:name for name in ('plc','fbd','grafcet','document_qa','general')})
    return g.compile()
