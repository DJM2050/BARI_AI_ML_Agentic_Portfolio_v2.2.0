from __future__ import annotations

import re
from dataclasses import dataclass

TOKEN = re.compile(r"[A-Za-z0-9_]+")


@dataclass(slots=True)
class ContextDoc:
    doc_id: str
    text: str
    kind: str = "note"


class RepositoryMemory:
    def __init__(self) -> None:
        self.docs: list[ContextDoc] = []

    def add(self, doc: ContextDoc) -> None:
        self.docs.append(doc)

    @staticmethod
    def _tokens(text: str) -> set[str]:
        return {t.lower() for t in TOKEN.findall(text)}

    def search(self, query: str, limit: int = 5) -> list[tuple[ContextDoc, float]]:
        q = self._tokens(query)
        scored: list[tuple[ContextDoc, float]] = []
        for doc in self.docs:
            d = self._tokens(doc.text)
            score = len(q & d) / max(len(q), 1)
            if score:
                scored.append((doc, score))
        return sorted(scored, key=lambda x: x[1], reverse=True)[:limit]
