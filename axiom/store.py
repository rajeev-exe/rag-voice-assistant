"""Single-writer local store with an atomically replaced corpus snapshot."""
import fcntl
import hashlib
import json
import os
import re
import tempfile
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from .core import Chunk, ingest, load_chunks

MAX_BYTES = 25 * 1024 * 1024
from .parsing import FORMATS as ALLOWED

class Store:
    def __init__(self, root='data/knowledge', identity=None):
        self.identity = identity or {}
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def snapshot(self):
        """Read docs and chunks together; old JSON files remain an import fallback."""
        path = self.root / 'snapshot.json'
        if path.exists():
            state = json.loads(path.read_text(encoding='utf-8'))
            return state['documents'], [Chunk(**c) for c in state['chunks']]
        manifest, chunks = self.root / 'manifest.json', self.root / 'chunks.json'
        return (json.loads(manifest.read_text(encoding='utf-8')) if manifest.exists() else [],
                load_chunks(chunks) if chunks.exists() else [])

    def documents(self):
        return self.snapshot()[0]

    def chunks(self):
        return self.snapshot()[1]

    def version(self):
        path = self.root / 'snapshot.json'
        if not path.exists(): path = self.root / 'chunks.json'
        return path.stat().st_mtime_ns if path.exists() else 0

    @staticmethod
    def _chunk_fingerprint(chunks):
        return hashlib.sha256('\n'.join(c.id for c in chunks).encode('utf-8')).hexdigest()

    def vectors_valid(self):
        path = self.root / 'vectors.npy'
        if not path.exists(): return False
        metadata = self.root / 'vectors.json'
        if not metadata.exists(): return True  # Existing legacy index; shape is checked when loaded.
        try:
            data = json.loads(metadata.read_text(encoding='utf-8'))
            return data['model'] == 'BAAI/bge-small-en-v1.5' and data['chunk_fingerprint'] == self._chunk_fingerprint(self.chunks())
        except (OSError, ValueError, KeyError):
            return False

    def _commit(self, docs, chunks):
        """An interruption before replace leaves the previous complete snapshot intact."""
        fd, name = tempfile.mkstemp(prefix='.snapshot-', dir=self.root)
        try:
            with os.fdopen(fd, 'w', encoding='utf-8') as f:
                json.dump({'documents': docs, 'chunks': [asdict(c) for c in chunks]}, f, ensure_ascii=False)
                f.flush()
                os.fsync(f.fileno())
            os.replace(name, self.root / 'snapshot.json')
        finally:
            if os.path.exists(name): os.unlink(name)

    def _invalidate_vectors(self):
        (self.root / 'vectors.npy').unlink(missing_ok=True)
        (self.root / 'vectors.json').unlink(missing_ok=True)

    def add(self, name, content, category='General', description='', size=180, overlap=35, on_progress=None, profile=None, prepare=None):
        name = Path(name).name
        if name.casefold() in {'rag_test_sheet_do_not_upload.pdf', 'test_set.jsonl'}:
            raise ValueError('Evaluation materials must stay outside the knowledge index')
        if Path(name).suffix.lower() not in ALLOWED: raise ValueError('Unsupported document format')
        if not content or len(content) > MAX_BYTES: raise ValueError('File is empty or exceeds 25 MiB')
        if not 0 <= overlap < size <= 2000: raise ValueError('Require 0 <= overlap < size <= 2000')
        digest = hashlib.sha256(content).hexdigest()
        with (self.root / '.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            docs, existing = self.snapshot()
            if self.identity and any(d['id'] == digest for d in docs):
                return next(d for d in docs if d['id'] == digest)
            if any(d['id'] == digest for d in docs): raise ValueError('Document already indexed')
            if any(d['id'][:16] == digest[:16] for d in docs): raise ValueError('Short document identifier collision')
            with tempfile.TemporaryDirectory(dir=self.root) as tmp:
                path = Path(tmp) / name
                path.write_bytes(content)
                chunks = ingest(path, size=size, overlap=overlap, on_progress=on_progress)
            if not chunks: raise ValueError('No text extracted; scanned pages may require OCR')
            previous = next((d for d in docs if d['name'].casefold() == name.casefold()), None)
            logical_id = hashlib.sha256(name.casefold().encode()).hexdigest()
            version = previous.get('version', 1) + 1 if previous else 1
            from .document_metadata import describe
            metadata = {**self.identity, **describe(name, chunks), 'document_id': logical_id, 'version': version}
            dates = {d for c in chunks for d in re.findall(r"\beffective date\s*:\s*(\d{4}-\d{2}-\d{2})\b",c.text,re.I)}
            if len(dates)==1:
                try:
                    metadata["effective_date"]=datetime.strptime(dates.pop(),"%Y-%m-%d").date().isoformat()
                except ValueError:
                    pass
            from dataclasses import replace
            chunks = [replace(c, metadata={**c.metadata, **metadata, 'chunk_id': c.id, 'source': c.source, 'page': c.page,
                       'previous_chunk': chunks[i-1].id if i else None, 'next_chunk': chunks[i+1].id if i+1<len(chunks) else None}) for i,c in enumerate(chunks)]
            doc = {**metadata, 'content_hash': digest, 'indexing_status': 'indexed', 'id': digest, 'name': name, 'category': category[:100], 'description': description[:500],
                   'created_at': datetime.now(timezone.utc).isoformat(), 'pages_with_text': len({c.page for c in chunks}),
                   'chunks': len(chunks), 'size_bytes': len(content), 'profile': profile,
                   'chunk_size': size, 'overlap': overlap}
            # Invalidate before commit: interruption can discard vectors, never pair stale ones with new chunks.
            if previous:
                docs = [d for d in docs if d != previous]
                existing = [c for c in existing if not c.id.startswith(previous['id'][:16] + ':')]
            publish = prepare(existing + chunks, on_progress) if prepare else None
            self._invalidate_vectors()
            self._commit(docs + [doc], existing + chunks)
            if publish:
                publish()
            if on_progress: on_progress({'stage':'indexed', 'chunks':len(chunks)})
            return doc

    def build_vectors(self, on_progress=None):
        import numpy as np
        from .core import Dense
        with (self.root / '.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            chunks = self.chunks()
            if not chunks: raise ValueError('Index documents first')
            vectors = Dense(chunks, on_progress=on_progress).vectors
            tmp = self.root / 'vectors.tmp.npy'
            if on_progress:
                on_progress({'stage':'indexing', 'completed':len(chunks), 'total':len(chunks)})
            np.save(tmp, vectors, allow_pickle=False)
            metadata = self.root / 'vectors.json.tmp'
            metadata.write_text(json.dumps({'model':Dense.model_name,'dimensions':vectors.shape[1], 'chunk_fingerprint':self._chunk_fingerprint(chunks)}), encoding='utf-8')
            os.replace(tmp, self.root / 'vectors.npy')
            os.replace(metadata, self.root / 'vectors.json')
            return vectors.shape

    def remove(self, digest):
        with (self.root / '.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            docs, chunks = self.snapshot()
            if not any(d['id'] == digest for d in docs): raise ValueError('Document not found')
            self._invalidate_vectors()
            self._commit([d for d in docs if d['id'] != digest],
                         [c for c in chunks if not c.id.startswith(digest[:16] + ':')])
