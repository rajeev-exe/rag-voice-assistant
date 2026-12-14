"""Existing retrieval adapter for the Gemini Live search_documents tool."""
from functools import lru_cache

import numpy as np

from .core import Dense, Retriever, select_evidence
from .store import Store


@lru_cache(maxsize=2)
def _retriever(version):
    store = Store()
    chunks = store.chunks()
    dense = None
    if store.vectors_valid():
        dense = Dense(chunks, np.load(store.root / "vectors.npy", allow_pickle=False))
    return Retriever(chunks, dense)


def search_documents(query):
    store = Store()
    chunks = store.chunks()
    retriever = _retriever(store.version())
    hits = retriever.search(
        query,
        "hybrid" if retriever.dense is not None else "bm25",
        k=5,
    )
    evidence = select_evidence(chunks, hits)
    return {
        "results": [
            {
                "id": f"S{i}",
                "source": chunk.source,
                "page": chunk.page,
                "text": chunk.text,
            }
            for i, (chunk, _) in enumerate(evidence, 1)
        ]
    }
