from __future__ import annotations

from dataclasses import dataclass, asdict
import re

_TOKEN=re.compile(r"[a-zA-Z0-9_]+")

def _tokens(text:str)->set[str]:
    return {x.lower() for x in _TOKEN.findall(text)}


@dataclass(frozen=True)
class PageElement:
    element_id: str
    page: int
    kind: str
    text: str
    tags: tuple[str,...] = ()


@dataclass(frozen=True)
class MultimodalHit:
    element_id: str
    page: int
    kind: str
    score: float
    citation: str

    def to_dict(self)->dict:
        return asdict(self)


def layout_chunks(elements:list[PageElement], max_text_chars:int=400)->list[PageElement]:
    out=[]
    for e in elements:
        if e.kind in {'table','image'} or len(e.text) <= max_text_chars:
            out.append(e); continue
        pieces=[e.text[i:i+max_text_chars] for i in range(0,len(e.text),max_text_chars)]
        out.extend(PageElement(f'{e.element_id}.{i+1}',e.page,e.kind,p,e.tags) for i,p in enumerate(pieces))
    return out


def search(query:str, elements:list[PageElement], top_k:int=4)->list[MultimodalHit]:
    q=_tokens(query)
    hits=[]
    for e in elements:
        content=_tokens(e.text+' '+' '.join(e.tags))
        overlap=len(q & content)/max(1,len(q))
        kind_bonus=0.08 if e.kind in {'table','image'} and q & set(e.tags) else 0.0
        score=round(overlap+kind_bonus,4)
        if score>0:
            hits.append(MultimodalHit(e.element_id,e.page,e.kind,score,f'[p.{e.page}:{e.element_id}]'))
    return sorted(hits,key=lambda h:(-h.score,h.page,h.element_id))[:top_k]


def evidence_pack(query:str,elements:list[PageElement],top_k:int=4)->dict:
    hits=search(query,elements,top_k)
    return {'query':query,'hits':[h.to_dict() for h in hits],'grounded':bool(hits),'pages':sorted({h.page for h in hits})}
