"""Incremental workspace indexes with one shared CPU encoder."""
from collections import OrderedDict
from functools import lru_cache
from threading import RLock
from pathlib import Path
from .core import Dense, Retriever
from .vector_store import LocalVectorStore

MODEL_LOCK = RLock()


@lru_cache(maxsize=1)
def encoder():
    try:
        from fastembed import TextEmbedding
        return TextEmbedding(model_name=Dense.model_name, threads=2,
            cache_dir=str(Path.home()/'.cache'/'rag-bridge-fastembed'), local_files_only=True)
    except Exception:
        return None


class SessionSearch:
    def __init__(self, store):
        self.store = store
        self.lock = RLock()
        self.version = None
        self.vectors = {}
        self.answers = OrderedDict()
        self.cache_hits = self.cache_misses = 0
        self.index = Retriever([])
        self.warning = ""

    def refresh(self, emit=None):
        with self.lock, MODEL_LOCK:
            version = self.store.version()
            if version == self.version:
                return
            chunks = self.store.chunks()
            self.prepare(chunks, emit)()

    def prepare(self, chunks, emit=None):
        """Build the replacement before Store publishes its snapshot."""
        from .hygiene import retrieval_chunks
        chunks = retrieval_chunks(chunks)
        with MODEL_LOCK:
            model = encoder() if chunks else None
            adapter = LocalVectorStore(model)
            dense = None
            vectors = {}
            warning = ""
            if chunks and model:
                new = [c for c in chunks if c.id not in self.vectors]
                encoded = model.passage_embed([c.index_text for c in new], batch_size=8, parallel=None) if new else ()
                for n, (c, v) in enumerate(zip(new, encoded, strict=True), 1):
                    vectors[c.id] = v
                    if emit and (n % 8 == 0 or n == len(new)):
                        emit({"stage":"embedding","chunks":n,"total":len(new)})
                vectors.update({c.id:self.vectors[c.id] for c in chunks if c.id in self.vectors})
                for c in chunks:
                    adapter.upsert(c,vectors[c.id])
                dense = adapter.dense()
            elif chunks:
                warning = "Cached embedding model unavailable. Using lexical retrieval."
            index = Retriever(chunks, dense)
        def publish():
            self.warning = warning
            self.vector_store = adapter
            self.index = index
            self.vectors = vectors
            self.version = self.store.version()
            self.answers.clear()
        return publish

    def search(self, query, scope, diagnostics=None, k=5, constant=60, mode=None):
        with self.lock, MODEL_LOCK:
            self.refresh()
            mode = mode or ("hybrid" if self.index.dense else "bm25")
            hits = self.index.search(query, mode, k, [scope] if scope else None, diagnostics, constant)
            return hits, mode
