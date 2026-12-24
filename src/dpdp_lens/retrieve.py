"""Search: find the paragraphs most likely to answer one requirement.

Two searches are done and their rankings are joined:
  - keyword search (BM25): good for exact words such as "grievance officer";
  - meaning search (embeddings): good for different wording, such as "remove your
    account" for "erasure". Pass llm=None to skip it.
Joining uses Reciprocal Rank Fusion: a paragraph gets 1 / (60 + its rank) points from
each search, so a paragraph that is high in both lists comes first.
"""

from __future__ import annotations

import re

import numpy as np
from rank_bm25 import BM25Okapi

from .checklist import Requirement
from .segment import Paragraph

RRF_K = 60      # the usual value from the Reciprocal Rank Fusion paper (Cormack et al., 2009)
_TOKEN = re.compile(r"[a-z0-9]+")


def _tokens(text: str) -> list[str]:
    """Split a text into small-letter words."""
    return _TOKEN.findall(text.lower())


def _doc(p: Paragraph) -> str:
    """What we search in: the heading plus the paragraph, because the heading often holds the key word."""
    return f"{p.section} {p.text}"


class Retriever:
    """Holds one policy, prepared for both searches."""

    def __init__(self, paragraphs: list[Paragraph], llm=None):
        self.paragraphs = paragraphs
        self.llm = llm
        self._bm25 = BM25Okapi([_tokens(_doc(p)) for p in paragraphs]) if paragraphs else None
        self._vectors = None
        if llm is not None and paragraphs:
            vecs = np.array(llm.embed([_doc(p)[:4000] for p in paragraphs]), dtype=np.float32)
            # Give every vector length 1, so that a simple dot product measures similarity.
            self._vectors = vecs / np.linalg.norm(vecs, axis=1, keepdims=True).clip(min=1e-9)

    def _bm25_rank(self, query: str) -> list[int]:
        """Paragraph numbers, best keyword match first."""
        scores = self._bm25.get_scores(_tokens(query))
        return [i for i in np.argsort(-scores) if scores[i] > 0]

    def _vector_rank(self, query: str) -> list[int]:
        """Paragraph numbers, closest meaning first."""
        q = np.array(self.llm.embed([query])[0], dtype=np.float32)
        q /= max(np.linalg.norm(q), 1e-9)
        return list(np.argsort(-(self._vectors @ q)))

    def search(self, req: Requirement, k: int = 6) -> list[Paragraph]:
        """The k best paragraphs for one requirement."""
        if not self.paragraphs:
            return []
        rankings = [self._bm25_rank(" ".join([req.title, *req.queries]))]
        if self._vectors is not None:
            rankings.append(self._vector_rank(f"{req.title}. {req.question}"))
        # Add up the points from both rankings.
        fused: dict[int, float] = {}
        for ranking in rankings:
            for rank, idx in enumerate(ranking):
                fused[int(idx)] = fused.get(int(idx), 0.0) + 1.0 / (RRF_K + rank + 1)
        top = sorted(fused, key=fused.get, reverse=True)[:k]
        return [self.paragraphs[i] for i in sorted(top)]   # document order reads better
