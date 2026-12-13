"""Exploratory page-level retrieval evaluation; no claims about answer quality."""
import argparse
import json
import statistics
from pathlib import Path
from time import perf_counter
import numpy as np
from axiom.core import Dense, Retriever
from axiom.store import Store


def evaluate(retriever, cases, mode):
    rows = []
    for item in cases:
        if item['refusal_expected']: continue
        start = perf_counter()
        hits = retriever.search(item['question'], mode, 5)
        elapsed = (perf_counter() - start) * 1000
        matching = [i for i, (chunk, _) in enumerate(hits, 1)
                    if chunk.source == item['source'] and chunk.page in item['pages']]
        rank = matching[0] if matching else None
        rows.append({'id': item['id'], 'question': item['question'], 'split': item['split'],
                     'rank': rank, 'latency_ms': elapsed,
                     'returned': [{'source': c.source, 'page': c.page, 'id': c.id} for c, _ in hits]})
    n = len(rows)
    if not n: raise ValueError('No answerable cases selected')
    return {'sample_count': n, **{f'page_hit_at_{k}': sum(r['rank'] is not None and r['rank'] <= k for r in rows)/n for k in (1,3,5)},
            'mrr_at_5': sum(1/r['rank'] if r['rank'] else 0 for r in rows)/n,
            'median_ms': statistics.median(r['latency_ms'] for r in rows), 'cases': rows}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--split', choices=['development','held_out','all'], default='all')
    parser.add_argument('--output', default='eval/latest_results.json')
    args = parser.parse_args()
    store = Store()
    chunks = store.chunks()
    if not chunks: raise SystemExit('Index documents in Knowledge Studio first')
    cases = json.loads(Path('eval/nasa_reference.json').read_text())
    if args.split != 'all': cases = [row for row in cases if row['split'] == args.split]
    vector_path = store.root / 'vectors.npy'
    dense = Dense(chunks, np.load(vector_path, allow_pickle=False)) if store.vectors_valid() else None
    retriever = Retriever(chunks, dense)
    results = {}
    for mode in ['bm25'] + (['dense','hybrid'] if dense else []):
        results[mode] = evaluate(retriever, cases, mode)
        result = results[mode]
        print(f"{mode}: n={result['sample_count']}, page hit@1/3/5={result['page_hit_at_1']:.3f}/{result['page_hit_at_3']:.3f}/{result['page_hit_at_5']:.3f}, MRR@5={result['mrr_at_5']:.3f}, median={result['median_ms']:.2f} ms")
    payload = {'description':'Exploratory; one or more labelled physical pages per question, incomplete relevance labels; page hit equals recall only for these single-page labels. Corpus inspected during authoring; held-out is not independently validated. No answer/refusal metrics.', 'split':args.split, 'results':results}
    Path(args.output).write_text(json.dumps(payload, indent=2), encoding='utf-8')
    print('Saved', args.output, '; generation, citation support, refusal and p95 not measured.')

if __name__ == '__main__': main()
