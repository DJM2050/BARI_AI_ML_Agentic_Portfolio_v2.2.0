from ai_native_portfolio.multimodal_rag import *

def test_layout_and_search():
    els=[PageElement('t',1,'text','hello '*200),PageElement('tbl',2,'table','latency 120 ms',('latency','metrics')),PageElement('img',3,'image','architecture diagram',('agent','graph'))]
    chunks=layout_chunks(els,100); assert len(chunks)>3
    hits=search('agent graph',chunks); assert hits[0].element_id=='img'
    pack=evidence_pack('latency metrics',chunks); assert pack['grounded'] and 2 in pack['pages']
