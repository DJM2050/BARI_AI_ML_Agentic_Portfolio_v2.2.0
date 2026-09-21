from __future__ import annotations

from dataclasses import dataclass, asdict
from collections import Counter
from math import sqrt
import re

_TOKEN = re.compile(r"[a-zA-Z0-9_]+")


def tokens(text: str) -> list[str]:
    return [x.lower() for x in _TOKEN.findall(text)]


@dataclass(frozen=True)
class Document:
    doc_id: str
    text: str
    entities: tuple[str, ...] = ()


@dataclass(frozen=True)
class RetrievalHit:
    doc_id: str
    score: float
    lexical: float
    vector: float
    graph_boost: float
    citation: str

    def to_dict(self) -> dict:
        return asdict(self)


def _cosine(a: Counter, b: Counter) -> float:
    dot = sum(a[k] * b[k] for k in a.keys() & b.keys())
    na = sqrt(sum(v*v for v in a.values()))
    nb = sqrt(sum(v*v for v in b.values()))
    return dot / (na * nb) if na and nb else 0.0


def retrieve(query: str, docs: list[Document], graph: dict[str, set[str]] | None = None, top_k: int = 3) -> list[RetrievalHit]:
    graph = graph or {}
    qt = tokens(query)
    qset = set(qt)
    qv = Counter(qt)
    raw = []
    for d in docs:
        dt = tokens(d.text + ' ' + ' '.join(d.entities))
        dset = set(dt)
        lexical = len(qset & dset) / max(1, len(qset))
        vector = _cosine(qv, Counter(dt))
        raw.append((d, lexical, vector))
    seed_ids = {d.doc_id for d, lex, vec in raw if max(lex, vec) > 0}
    hits = []
    for d, lexical, vector in raw:
        neighbors = graph.get(d.doc_id, set())
        graph_boost = 0.15 if neighbors & seed_ids else 0.0
        score = round(0.45 * lexical + 0.45 * vector + graph_boost, 4)
        if score > 0:
            hits.append(RetrievalHit(d.doc_id, score, round(lexical,4), round(vector,4), graph_boost, f'[{d.doc_id}]'))
    return sorted(hits, key=lambda h: (-h.score, h.doc_id))[:top_k]


def context_pack(query: str, docs: list[Document], graph: dict[str, set[str]] | None = None, top_k: int = 3) -> dict:
    hits = retrieve(query, docs, graph, top_k)
    by_id = {d.doc_id: d for d in docs}
    confidence = round(sum(h.score for h in hits) / max(1, len(hits)), 3)
    return {
        'query': query,
        'confidence': confidence,
        'needs_abstention': confidence < 0.2,
        'contexts': [{'doc_id': h.doc_id, 'text': by_id[h.doc_id].text, 'citation': h.citation, 'score': h.score} for h in hits],
    }
