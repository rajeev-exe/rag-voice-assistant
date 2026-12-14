"""One cached retriever per runtime, with incremental CPU embeddings."""
from threading import RLock
from .core import Dense, Retriever


class SessionSearch:
    def __init__(self, store):
        self.store = store
        self.lock = RLock()
        self.version = None
        self.encoder = None
        self.attempted = False
        self.vectors = {}
        self.index = Retriever([])
        self.warning = ""

    def refresh(self, emit=None):
        version = self.store.version()
        if version == self.version:
            return
        chunks = self.store.chunks()
        if chunks and not self.attempted:
            self.attempted = True
            try:
                from fastembed import TextEmbedding
                self.encoder = TextEmbedding(model_name=Dense.model_name, threads=2, local_files_only=True)
            except Exception:
                self.warning = "Cached embedding model unavailable. Using lexical retrieval."
        dense = None
        if chunks and self.encoder:
            try:
                new = [c for c in chunks if c.id not in self.vectors]
                encoded = self.encoder.passage_embed([c.text for c in new],batch_size=8,parallel=None) if new else ()
                for n,(c, vector) in enumerate(zip(new,encoded,strict=True),1):
                    self.vectors[c.id] = vector
                    if emit and (n%8 == 0 or n == len(new)):
                        emit({"stage":"embedding","chunks":n,"total":len(new)})
                dense = Dense(chunks,[self.vectors[c.id] for c in chunks],model=self.encoder)
            except Exception:
                self.warning = "Embedding unavailable. Using lexical retrieval."
        self.vectors = {c.id:self.vectors[c.id] for c in chunks if c.id in self.vectors}
        self.index = Retriever(chunks,dense)
        self.version = version

    def search(self, query, scope):
        with self.lock:
            self.refresh()
            mode = "hybrid" if self.index.dense else "bm25"
            hits = self.index.search(query,mode,5,[scope] if scope else None)
            return hits,mode
