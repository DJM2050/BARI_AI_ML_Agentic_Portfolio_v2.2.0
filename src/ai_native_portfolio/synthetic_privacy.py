from __future__ import annotations

from dataclasses import dataclass, asdict
from statistics import mean, pstdev
import random
import re

_EMAIL=re.compile(r"\b[^\s@]+@[^\s@]+\.[^\s@]+\b")
_PHONE=re.compile(r"\+?\d[\d\- ]{7,}\d")


@dataclass(frozen=True)
class PrivacyReport:
    exact_match_rate:float
    mean_distance:float
    pii_hits:int
    pass_gate:bool

    def to_dict(self)->dict:
        return asdict(self)


def redact_pii(text:str)->str:
    return _PHONE.sub('[PHONE]',_EMAIL.sub('[EMAIL]',text))


def synthesize_numeric(values:list[float],n:int,seed:int=7)->list[float]:
    if not values or n<0: raise ValueError('values required and n must be non-negative')
    rng=random.Random(seed); mu=mean(values); sigma=pstdev(values) or 1.0
    return [round(rng.gauss(mu,sigma),4) for _ in range(n)]


def privacy_report(real:list[float],synthetic:list[float],pii_texts:list[str]|None=None,max_exact_match_rate:float=0.05)->PrivacyReport:
    if not synthetic: raise ValueError('synthetic must be non-empty')
    exact=sum(v in set(real) for v in synthetic)/len(synthetic)
    denom=pstdev(real) or 1.0
    dist=abs(mean(real)-mean(synthetic))/denom
    pii_hits=sum(bool(_EMAIL.search(t) or _PHONE.search(t)) for t in (pii_texts or []))
    return PrivacyReport(round(exact,4),round(dist,4),pii_hits,exact<=max_exact_match_rate and pii_hits==0)
