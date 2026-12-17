"""Optional CPU reranker. Runtime loads only weights already on disk."""
from functools import lru_cache
from .session_search import MODEL_LOCK


@lru_cache(maxsize=1)
def model():
    from fastembed.rerank.cross_encoder import TextCrossEncoder
    return TextCrossEncoder(model_name="Xenova/ms-marco-MiniLM-L-6-v2", threads=2, local_files_only=True)


def rerank(query, hits):
    with MODEL_LOCK:
        scores = model().rerank(query, [c.text for c,_ in hits], batch_size=8)
        return sorted(((c,float(s)) for (c,_),s in zip(hits,scores,strict=True)), key=lambda hit:-hit[1])
