import argparse
from pathlib import Path
import numpy as np
from axiom.core import Dense, ingest, save_chunks

p = argparse.ArgumentParser()
p.add_argument("files", nargs="+")
p.add_argument("--dense", action="store_true")
p.add_argument("--out", default="data/index")
a = p.parse_args()
root = Path(a.out)
root.mkdir(parents=True, exist_ok=True)
chunks = list({c.id: c for file in a.files for c in ingest(file)}.values())
if not chunks:
    raise SystemExit("No extractable text; scanned PDFs need OCR first")
# Invalidate old vectors before replacing the chunk index.
(root / "vectors.npy").unlink(missing_ok=True)
save_chunks(chunks, root / "chunks.json")
if a.dense:
    dense = Dense(chunks)
    np.save(root / "vectors.npy", dense.vectors, allow_pickle=False)
print(f"Indexed {len(chunks)} chunks from {len(a.files)} input files")
