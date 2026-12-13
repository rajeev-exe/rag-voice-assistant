import argparse
import json
from pathlib import Path
from time import perf_counter
import numpy as np
from axiom.core import Dense, Retriever, load_chunks

p = argparse.ArgumentParser()
p.add_argument('--index', default='data/index')
p.add_argument('--questions', default='eval/seed_nasa.json')
p.add_argument('--mode', choices=['bm25','dense','hybrid'], default='bm25')
a = p.parse_args()
root = Path(a.index)
chunks = load_chunks(root / 'chunks.json')
dense = Dense(chunks, np.load(root / 'vectors.npy', allow_pickle=False)) if a.mode != 'bm25' else None
r = Retriever(chunks, dense)
rows = json.loads(Path(a.questions).read_text())
recalls, times = [], []
for row in rows:
    start = perf_counter()
    hits = r.search(row['question'], a.mode)
    times.append((perf_counter()-start)*1000)
    pages = {c.page for c, _ in hits if c.source == 'nasa_systems_engineering_handbook.pdf'}
    gold = set(row['pages'])
    recall = len(gold & pages) / len(gold)
    recalls.append(recall)
    print(f"recall={recall:.2f} pages={sorted(pages)} | {row['question']}")
print(f"Mean page recall@5={np.mean(recalls):.3f}; median retrieval={np.median(times):.2f}ms; n={len(rows)}")
print('Seed test only; not an answer-quality or production benchmark.')
