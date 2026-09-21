from __future__ import annotations

from dataclasses import dataclass, asdict
import re

_TOKEN=re.compile(r"[a-zA-Z0-9_]+")
def _tok(s:str)->set[str]: return {x.lower() for x in _TOKEN.findall(s)}


@dataclass(frozen=True)
class EvidenceItem:
    source_id:str
    claim:str
    polarity:int=1
    reproducible:bool=True


@dataclass(frozen=True)
class Hypothesis:
    question:str
    expected_direction:int=1


def gather(hypothesis:Hypothesis,evidence:list[EvidenceItem],top_k:int=5)->list[dict]:
    q=_tok(hypothesis.question)
    scored=[]
    for e in evidence:
        overlap=len(q & _tok(e.claim))/max(1,len(q))
        if overlap:
            scored.append((overlap,e))
    return [dict(asdict(e), relevance=round(s,4)) for s,e in sorted(scored,key=lambda x:(-x[0],x[1].source_id))[:top_k]]


def synthesize(hypothesis:Hypothesis,evidence:list[EvidenceItem])->dict:
    gathered=gather(hypothesis,evidence)
    support=sum(x['relevance'] for x in gathered if x['polarity']==hypothesis.expected_direction)
    contradict=sum(x['relevance'] for x in gathered if x['polarity']!=hypothesis.expected_direction)
    reproducible=sum(x['reproducible'] for x in gathered)
    confidence=support/(support+contradict) if support+contradict else 0.0
    return {'hypothesis':hypothesis.question,'support':round(support,3),'contradiction':round(contradict,3),'confidence':round(confidence,3),'reproducible_evidence':reproducible,'evidence':gathered}


def replication_checklist(has_code:bool,has_data:bool,seeded:bool,metrics_defined:bool)->dict:
    checks={'code':has_code,'data':has_data,'seed':seeded,'metrics':metrics_defined}
    return {'ready':all(checks.values()),'checks':checks,'missing':[k for k,v in checks.items() if not v]}
