"""PDF ingestion, lexical retrieval, optional semantic retrieval and rank fusion."""
import hashlib
import math
from time import perf_counter
import re
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
import json

ANSWER_CONTEXT_CHARS = 12000


@dataclass(frozen=True)
class Chunk:
    id: str
    source: str
    page: int
    text: str


def tokenize(text):
    return re.findall(r"[\w]+(?:[-.][\w]+)*", text.lower())


def chunk_text(text, size=180, overlap=35):
    if not 0 <= overlap < size:
        raise ValueError("Require 0 <= overlap < size")
    words = text.split()
    for start in range(0, len(words), size - overlap):
        yield " ".join(words[start:start + size])
        if start + size >= len(words):
            break


def ingest(path, size=180, overlap=35, on_progress=None):
    from pypdf import PdfReader
    path = Path(path)
    if path.suffix.lower() not in {".pdf", ".txt", ".md"}:
        raise ValueError("Only PDF, TXT and MD supported")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()[:16]
    if path.suffix.lower() == ".pdf":
        reader = PdfReader(path)
        total = len(reader.pages)
        pages = ((i, page.extract_text() or "") for i, page in enumerate(reader.pages, 1))
    else:
        total = 1
        pages = [(1, path.read_text(encoding="utf-8"))]
    chunks = []
    for page, text in pages:
        if on_progress:
            on_progress({'stage':'extraction', 'page':page, 'total_pages':total, 'chunks':len(chunks)})
        for i, part in enumerate(chunk_text(text, size=size, overlap=overlap)):
            chunks.append(Chunk(f"{digest}:{page}:{i}", path.name, page, part))
        if on_progress:
            on_progress({'stage':'chunking', 'page':page, 'total_pages':total, 'chunks':len(chunks),
                         'sample':chunks[-1].text[:180] if chunks and chunks[-1].page==page else ''})
    return chunks


def save_chunks(chunks, path):
    Path(path).write_text(json.dumps([asdict(c) for c in chunks], ensure_ascii=False), encoding="utf-8")


def load_chunks(path):
    return [Chunk(**x) for x in json.loads(Path(path).read_text(encoding="utf-8"))]


def select_evidence(corpus, candidates, maximum_chars=ANSWER_CONTEXT_CHARS):
    """Use the full small library, otherwise keep the best retrieved passages."""
    corpus = list(corpus)
    if corpus and sum(len(chunk.text) for chunk in corpus) <= maximum_chars:
        return [(chunk, 0.0) for chunk in corpus]
    return candidates[:5]


class BM25:
    def __init__(self, chunks):
        self.chunks = chunks
        self.counts = [Counter(tokenize(c.text)) for c in chunks]
        self.lengths = [sum(c.values()) for c in self.counts]
        self.avg = sum(self.lengths) / max(1, len(self.lengths)) or 1
        self.df = Counter(word for c in self.counts for word in c)

    def search(self, query, k=10):
        scores = []
        for i, counts in enumerate(self.counts):
            score = 0.0
            for word in set(tokenize(query)):
                tf = counts[word]
                if tf:
                    df = self.df[word]
                    idf = math.log(1 + (len(self.chunks) - df + 0.5) / (df + 0.5))
                    score += idf * tf * 2.5 / (tf + 1.5 * (0.25 + 0.75 * self.lengths[i] / self.avg))
            if score > 0:
                scores.append((i, score))
        return sorted(scores, key=lambda x: (-x[1], x[0]))[:k]


def normalize(matrix):
    import numpy as np
    matrix = np.asarray(matrix, dtype=np.float32)
    return matrix / np.maximum(np.linalg.norm(matrix, axis=-1, keepdims=True), 1e-12)


class Dense:
    model_name = "BAAI/bge-small-en-v1.5"

    def __init__(self, chunks, vectors=None, on_progress=None, model=None):
        import numpy as np
        from fastembed import TextEmbedding
        self.model = model if model is not None else TextEmbedding(model_name=self.model_name, threads=2)
        if vectors is None:
            vectors = []
            for vector in self.model.passage_embed([c.text for c in chunks], batch_size=8, parallel=None):
                vectors.append(vector)
                if on_progress and (len(vectors) % 8 == 0 or len(vectors) == len(chunks)):
                    on_progress({'stage':'embedding', 'completed':len(vectors), 'total':len(chunks)})
        self.vectors = normalize(vectors)
        if self.vectors.shape != (len(chunks), 384):
            raise ValueError("Index shape does not match corpus / embedding model")

    def search(self, query, k=10):
        q = normalize(next(iter(self.model.query_embed(query))))
        scores = self.vectors @ q
        return [(int(i), float(scores[i])) for i in scores.argsort()[::-1][:k]]


def fuse(*rankings, constant=60):
    scores = Counter()
    for ranking in rankings:
        for rank, (i, _) in enumerate(ranking, 1):
            scores[i] += 1 / (constant + rank)
    return sorted(scores.items(), key=lambda x: (-x[1], x[0]))


class Retriever:
    def __init__(self, chunks, dense=None):
        self.chunks = chunks
        self.lexical = BM25(chunks)
        self.dense = dense

    def search(self, query, mode="bm25", k=5, document_ids=None, diagnostics=None):
        if not query.strip():
            return []
        allowed = None if document_ids is None else {d[:16] for d in document_ids}
        if allowed is not None and not allowed:
            return []
        # Rank within scope before selecting candidates so filtering cannot hide relevant results.
        limit = len(self.chunks) if allowed is not None else max(k, 15)
        keep = lambda ranking: [(i, score) for i, score in ranking if allowed is None or self.chunks[i].id.split(":", 1)[0] in allowed][:max(k, 15)]
        started = perf_counter()
        lexical = keep(self.lexical.search(query, limit))
        if diagnostics is not None:
            diagnostics["BM25 ms"] = round((perf_counter()-started)*1000, 2)
        if mode == "bm25":
            results = lexical
        elif mode in {"dense", "hybrid"} and self.dense is not None:
            started = perf_counter()
            ranking = self.dense.search(query, len(self.chunks) if diagnostics is not None else limit)
            dense = keep(ranking)
            if diagnostics is not None:
                diagnostics["Vector ms"] = round((perf_counter()-started)*1000, 2)
                diagnostics["cosines"] = {self.chunks[i].id: score for i,score in ranking}
            started = perf_counter()
            results = dense if mode == "dense" else fuse(lexical, dense)
            if diagnostics is not None and mode == "hybrid":
                diagnostics["Fusion ms"] = round((perf_counter()-started)*1000, 2)
        else:
            raise ValueError("Build/load the dense index first")
        return [(self.chunks[i], score) for i, score in results[:k]]
