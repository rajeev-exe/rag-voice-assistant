"""PDF ingestion, lexical retrieval, optional semantic retrieval and rank fusion."""
import hashlib
import os
import math
from time import perf_counter
import re
from collections import Counter
from dataclasses import asdict, dataclass, field
from pathlib import Path
import json

ANSWER_CONTEXT_CHARS = max(2000, min(16000, int(os.getenv("RAG_CONTEXT_CHARS", "12000"))))


@dataclass(frozen=True)
class Chunk:
    id: str
    source: str
    page: int
    text: str
    section: str = ""
    parent: str = ""
    metadata: dict = field(default_factory=dict, compare=False, hash=False)

    @property
    def index_text(self):
        return f"{self.source} / {self.metadata.get('primary_subject', '')} / {self.section} / {' '.join(self.metadata.get('page_headings', []))}\n{self.text}"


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


def structured_spans(text, size=220, overlap=30):
    """Return exact source spans, preferring paragraph and sentence boundaries.

    Overlap repeats complete sentences. A single long sentence is retained
    whole, because splitting it would destroy the source's meaning.
    """
    sentences = []
    for paragraph in re.finditer(r"\S[\s\S]*?(?=\n\s*\n|\Z)", text):
        base = paragraph.start()
        body = paragraph.group().rstrip()
        for match in re.finditer(r"\S[\s\S]*?(?:[.!?](?=\s|$)|(?=\Z))", body):
            start, end = base + match.start(), base + match.end()
            if text[start:end].strip():
                sentences.append((start, end))
    result = []
    group = []
    count = 0
    for span in sentences:
        words = len(text[span[0]:span[1]].split())
        if group and count + words > size:
            result.append((group[0][0], group[-1][1]))
            tail = []
            tail_words = 0
            for old in reversed(group):
                n = len(text[old[0]:old[1]].split())
                if tail_words + n > overlap:
                    break
                tail.insert(0, old)
                tail_words += n
            group, count = tail, tail_words
        group.append(span)
        count += words
    if group:
        final = (group[0][0], group[-1][1])
        if not result or final != result[-1]:
            result.append(final)
    return result


def ingest(path, size=180, overlap=35, on_progress=None):
    from .parsing import FORMATS, pages
    path = Path(path)
    if path.suffix.lower() not in FORMATS:
        raise ValueError("Unsupported document format")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()[:16]
    total, blocks_by_page = pages(path)
    chunks = []
    overlap_text = ""
    if on_progress:
        on_progress({'stage':'cleaning'})
    for page, blocks in enumerate(blocks_by_page, 1):
        if on_progress:
            on_progress({'stage':'extraction', 'page':page, 'total_pages':total, 'chunks':len(chunks)})
        section = ""
        section_number = 0
        page_headings = []
        index = 0
        for block_no, block in enumerate(blocks):
            kind, text = block[:2]
            base_offset = block[2] if len(block) > 2 else 0
            metadata = {}
            if kind == "row":
                metadata["cells"] = text
                text = " | ".join(f"{k}: {v}" for k,v in text.items())
            if kind == "heading":
                section = text
                page_headings.append(text)
                section_number += 1
                if on_progress:
                    on_progress({'stage':'detecting_sections','page':page,'section_id':f"{digest}:{page}:section{section_number}",'section_title':text})
                continue
            if not text.strip():
                continue
            if kind == "row" and len(text) > ANSWER_CONTEXT_CHARS:
                raise ValueError("Table row exceeds the context budget")
            parent = (f"{digest}:{page}:section{section_number}" if path.suffix.lower() == ".pdf"
                      else f"{digest}:{page}:block{block_no}")
            spans = [(0, len(text))] if kind == "row" else structured_spans(text, size, overlap)
            if on_progress:
                on_progress({'stage':f"chunking:{parent}",'page':page,'section_id':parent,'section_title':section})
            for start, end in spans:
                part = text[start:end]
                if not part.strip():
                    continue
                char_start = base_offset + start
                char_end = base_offset + end
                shared = 0
                limit = min(len(overlap_text), len(part))
                for length in range(limit, 0, -1):
                    if overlap_text[-length:] == part[:length]:
                        shared = length
                        break
                chunk_type = "table" if kind == "row" else "bullet-list" if re.search(r"(?:^|\n)\s*(?:[-*•]|\d+[.)])\s+", part) else "sentence-split" if len(spans) > 1 else "paragraph"
                chunk_meta = {**metadata, "page_headings": list(page_headings), "chunk_index": index, "parent_section_id": parent,
                              "chunk_type": chunk_type}
                chunk_meta.update(char_start=char_start, char_end=char_end)
                chunk = Chunk(f"{digest}:{page}:{index}", path.name, page, part, section, parent, chunk_meta)
                chunks.append(chunk)
                if on_progress:
                    on_progress({'stage':'chunk_created','page':page,'section_title':section,
                                 'chunk':{'chunk_id':chunk.id,'parent_section_id':parent,'page':page,
                                          'section_title':section,'char_start':char_start,'char_end':char_end,
                                          'token_count':len(part.split()),'text':part,'overlap_with_previous':shared,
                                          'chunk_type':chunk_type}})
                overlap_text = part
                index += 1
            if on_progress and text.count("\ufffd") > len(text) * .01:
                on_progress({"stage":"warning","page":page,"message":"Text contains replacement characters"})
        if on_progress and not index:
            on_progress({"stage":"warning","page":page,"message":"Page contains no extractable text"})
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
        self.counts = [Counter(tokenize(c.index_text)) for c in chunks]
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
        self.model = model if model is not None else TextEmbedding(model_name=self.model_name, threads=2,
            cache_dir=str(Path.home()/'.cache'/'rag-bridge-fastembed'), local_files_only=True)
        if vectors is None:
            vectors = []
            for vector in self.model.passage_embed([c.index_text for c in chunks], batch_size=8, parallel=None):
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

    def search(self, query, mode="bm25", k=5, document_ids=None, diagnostics=None, constant=60):
        if not query.strip():
            return []
        allowed = None if document_ids is None else {d[:16] for d in document_ids}
        if allowed is not None and not allowed:
            return []
        if allowed is not None:
            indices = [i for i,c in enumerate(self.chunks) if c.id.split(":", 1)[0] in allowed or c.metadata.get("document_id", "")[:16] in allowed]
            if not indices:
                return []
            subset = [self.chunks[i] for i in indices]
            dense = Dense(subset, self.dense.vectors[indices], model=self.dense.model) if self.dense and mode != "bm25" else None
            return Retriever(subset, dense).search(query, mode, k, diagnostics=diagnostics, constant=constant)
        limit = max(k,15)
        started = perf_counter()
        lexical = self.lexical.search(query, limit) if mode != "dense" else []
        if diagnostics is not None:
            diagnostics["bm25"] = [self.chunks[i].id for i,_ in lexical]
            diagnostics["BM25 ms"] = round((perf_counter()-started)*1000, 2)
        if mode == "bm25":
            results = lexical
        elif mode in {"dense", "hybrid"} and self.dense is not None:
            started = perf_counter()
            ranking = self.dense.search(query, limit)
            dense = ranking
            if diagnostics is not None:
                diagnostics["dense"] = [self.chunks[i].id for i,_ in dense]
                diagnostics["Vector ms"] = round((perf_counter()-started)*1000, 2)
                diagnostics["cosines"] = {self.chunks[i].id: score for i,score in ranking}
            started = perf_counter()
            results = dense if mode == "dense" else fuse(lexical, dense, constant=constant)
            if diagnostics is not None and mode == "hybrid":
                diagnostics["Fusion ms"] = round((perf_counter()-started)*1000, 2)
        else:
            raise ValueError("Build/load the dense index first")
        if diagnostics is not None:
            diagnostics["ranked"] = [self.chunks[i].id for i,_ in results]
        return [(self.chunks[i], score) for i, score in results[:k]]
