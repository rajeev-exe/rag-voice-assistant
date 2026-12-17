"""Local exact-search adapter. Each instance belongs to one authorized workspace."""
from typing import Protocol
from .core import Dense


class VectorStore(Protocol):
    def upsert(self, chunk, vector): ...
    def delete_document(self, document_id): ...
    def metadata(self, chunk_id): ...
    def invalidate(self): ...
    def search(self, query, k, identity, document_ids): ...


class LocalVectorStore:
    def __init__(self, model):
        self.model=model
        self.entries={}
        self._dense=None

    def upsert(self,chunk,vector):
        self.entries[chunk.id]=(chunk,vector)
        self.invalidate()

    def delete_document(self,document_id):
        self.entries={key:item for key,item in self.entries.items() if item[0].metadata.get("document_id")!=document_id}
        self.invalidate()

    def metadata(self,chunk_id):
        return self.entries[chunk_id][0].metadata.copy()

    def invalidate(self):
        self._dense=None

    def dense(self):
        if self.entries and self._dense is None:
            chunks,vectors=zip(*self.entries.values())
            self._dense=Dense(chunks,vectors,model=self.model)
        return self._dense

    def search(self,query,k,identity,document_ids=None):
        selected=LocalVectorStore(self.model)
        for c,v in self.entries.values():
            if all(c.metadata.get(key)==value for key,value in identity.items()) and (
                    document_ids is None or c.metadata.get("document_id") in document_ids):
                selected.upsert(c,v)
        dense=selected.dense()
        ids=list(selected.entries)
        return [(ids[i],s) for i,s in dense.search(query,k)] if dense else []
