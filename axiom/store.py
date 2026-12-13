"""Single-writer local document store. Documents remain on this machine."""
import fcntl
import hashlib
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from .core import ingest, save_chunks, load_chunks

MAX_BYTES = 25 * 1024 * 1024
ALLOWED = {'.pdf', '.txt', '.md'}

class Store:
    def __init__(self, root='data/knowledge'):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        (self.root / 'documents').mkdir(exist_ok=True)

    def documents(self):
        path = self.root / 'manifest.json'
        return json.loads(path.read_text(encoding='utf-8')) if path.exists() else []

    def chunks(self):
        path = self.root / 'chunks.json'
        return load_chunks(path) if path.exists() else []

    def add(self, name, content, category='General', description='', size=180, overlap=35):
        name = Path(name).name
        suffix = Path(name).suffix.lower()
        if suffix not in ALLOWED:
            raise ValueError('Supported formats: PDF, TXT, MD')
        if not content or len(content) > MAX_BYTES:
            raise ValueError('File is empty or exceeds 25 MiB')
        if not 0 <= overlap < size <= 2000:
            raise ValueError('Require 0 <= overlap < size <= 2000')
        digest = hashlib.sha256(content).hexdigest()
        with (self.root / '.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            docs = self.documents()
            if any(d['id'] == digest for d in docs):
                raise ValueError('Document already indexed')
            # Extract from an isolated temporary file before changing persistent state.
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / name
                path.write_bytes(content)
                chunks = ingest(path, size=size, overlap=overlap)
            if not chunks:
                raise ValueError('No text extracted; scanned pages may require OCR')
            doc = {'id': digest, 'name': name, 'category': category[:100],
                   'description': description[:500], 'created_at': datetime.now(timezone.utc).isoformat(),
                   'pages_with_text': len({c.page for c in chunks}), 'chunks': len(chunks),
                   'size_bytes': len(content)}
            # Write replacement files first; vector data is invalidated when corpus changes.
            all_chunks = self.chunks() + chunks
            temp_chunks = self.root / 'chunks.json.tmp'
            save_chunks(all_chunks, temp_chunks)
            temp_manifest = self.root / 'manifest.json.tmp'
            temp_manifest.write_text(json.dumps(docs + [doc], ensure_ascii=False, indent=2), encoding='utf-8')
            (self.root / 'vectors.npy').unlink(missing_ok=True)
            (self.root / 'vectors.json').unlink(missing_ok=True)
            os.replace(temp_chunks, self.root / 'chunks.json')
            os.replace(temp_manifest, self.root / 'manifest.json')
            return doc

    def build_vectors(self):
        """Serialize model build with corpus writes and bind vectors to chunk IDs."""
        import numpy as np
        from .core import Dense
        with (self.root / '.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            chunks = self.chunks()
            if not chunks:
                raise ValueError('Index documents first')
            vectors = Dense(chunks).vectors
            tmp = self.root / 'vectors.tmp.npy'
            np.save(tmp, vectors, allow_pickle=False)
            os.replace(tmp, self.root / 'vectors.npy')
            return vectors.shape

    def remove(self, digest):
        with (self.root / '.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            docs = self.documents()
            if not any(d['id'] == digest for d in docs):
                raise ValueError('Document not found')
            chunks = [c for c in self.chunks() if not c.id.startswith(digest[:16] + ':')]
            tmp = self.root / 'chunks.json.tmp'
            save_chunks(chunks, tmp)
            mtmp = self.root / 'manifest.json.tmp'
            mtmp.write_text(json.dumps([d for d in docs if d['id'] != digest], ensure_ascii=False, indent=2), encoding='utf-8')
            (self.root / 'vectors.npy').unlink(missing_ok=True)
            (self.root / 'vectors.json').unlink(missing_ok=True)
            os.replace(tmp, self.root / 'chunks.json')
            os.replace(mtmp, self.root / 'manifest.json')
