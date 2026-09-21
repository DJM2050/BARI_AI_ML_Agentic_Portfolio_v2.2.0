from ai_native_portfolio.advanced_rag import *

def test_hybrid_retrieval_and_graph_boost():
    docs=[Document('a','agent evaluation harness regression tests',('evals',)),Document('b','tool policy and sandbox controls',('agents',)),Document('c','financial forecast model')]
    graph={'b':{'a'}}
    hits=retrieve('agent eval tests',docs,graph)
    assert hits[0].doc_id=='a' and all(h.citation for h in hits)
    pack=context_pack('agent eval tests',docs,graph)
    assert pack['contexts'] and not pack['needs_abstention']

def test_abstention():
    pack=context_pack('quantum bananas',[Document('x','unrelated text')])
    assert pack['needs_abstention']


def test_hit_dict_and_empty_query():
    h=RetrievalHit('x',1,.5,.5,0,'[x]'); assert h.to_dict()['doc_id']=='x'
    assert retrieve('',[Document('x','text')])==[]
