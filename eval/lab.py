"""Offline paired experiments over a fixed, synthetic corpus."""
import argparse
from dataclasses import replace
import json
from math import ceil, log2
from pathlib import Path
from statistics import mean, median
from tempfile import TemporaryDirectory
from time import perf_counter
from axiom.core import Dense, Retriever, ingest
from axiom.config import PROFILES
from axiom.intelligence import Options, intelligence
from axiom.session_search import encoder
ROOT = Path(__file__).parent / "synthetic"


def metrics(ranking, grades, k):
    ranked = list(dict.fromkeys(ranking))[:k]
    hits = [i for i,doc in enumerate(ranked,1) if grades.get(doc,0)>0]
    gains = [grades.get(doc,0) for doc in ranked]
    dcg = lambda g: sum((2**v-1)/log2(i+2) for i,v in enumerate(g))
    ideal = dcg(sorted(grades.values(),reverse=True)[:k])
    return dict(recall=len(hits)/len(grades), precision=len(hits)/k, mrr=1/hits[0] if hits else 0,
                ndcg=dcg(gains)/ideal, hit_rate=int(bool(hits)))


def run(profile, options, corpus, cases):
    with TemporaryDirectory() as tmp:
        chunks=[]
        for doc,body in corpus.items():
            path=Path(tmp)/(doc+'.txt')
            path.write_text(body)
            chunks.extend(ingest(path,*PROFILES[profile]))
    model = encoder() if options.mode != 'bm25' else None
    if options.mode != 'bm25' and model is None:
        raise ValueError('BGE weights unavailable')
    index=Retriever(chunks,Dense(chunks,model=model) if model else None)
    documents={c.id:Path(c.source).stem for c in chunks}
    def retrieve(q,trace,opts):
        return index.search(q,opts.mode,opts.k*(2 if opts.rerank else 1),diagnostics=trace),opts.mode
    rows=[]
    for case in cases:
        start=perf_counter()
        gen=intelligence(case['question'],case['previous'],chunks,retrieve,options)
        try:
            while True:
                next(gen)
        except StopIteration as done:
            answer,sources,trace=done.value
        if options.rerank and any("Reranker unavailable" in warn for warn in trace["warnings"]):
            raise ValueError("Cached reranker unavailable")
        ms=(perf_counter()-start)*1000
        labels=case['relevant_document_ids']
        ranked=[documents[x] for x in trace.get('reranked',trace['retrieved'])]
        status=trace['status']
        correct=(status==case['expected_answer'] if not labels else
                 status=='answered' and all(piece.casefold() in answer.casefold() for piece in case['required']))
        ctx={documents[x] for x in trace['context']}
        rows.append(dict(id=case['id'],answer=answer,status=status,context_documents=list(dict.fromkeys(documents[x] for x in trace["context"])),correct=int(correct),ms=round(ms,3),
            retrieval=metrics(ranked,{d:1 for d in labels},options.k) if labels else None,
            cited_label_precision=(sum(documents[s['id']] in labels for i,s in enumerate(sources,1) if f"[S{i}]" in answer) /
                max(1,sum(f"[S{i}]" in answer for i in range(1,len(sources)+1)))) if labels else None,
            context_precision=len(ctx.intersection(labels))/len(ctx) if ctx else None,
            context_recall=len(ctx.intersection(labels))/len(labels) if labels else None,
            citation_validity=trace['citations_valid'],support_check=trace['support_validation'],
            refusal_correct=(status=='refused')==case['expected_refusal']))
    quality=[r['retrieval'] for r in rows if r['retrieval']]
    times=sorted(r['ms'] for r in rows)
    def avg_available(key):
        values=[r[key] for r in rows if r[key] is not None]
        return mean(values) if values else None
    cited=[r for r in rows if r['support_check'] in {'passed','failed'}]
    generation=dict(reference_phrase_correctness=mean(r['correct'] for r in rows),
        faithfulness_support_proxy=mean(r['support_check']=='passed' for r in cited) if cited else None,
        answer_relevancy_cited_label_proxy=avg_available('cited_label_precision'),
        citation_validity=avg_available('citation_validity'),context_precision=avg_available('context_precision'),
        context_recall=avg_available('context_recall'),refusal_correctness=avg_available('refusal_correct'))
    return dict(generation=generation,cases=len(rows),retrieval={k:mean(x[k] for x in quality) for k in quality[0]},
        correctness=mean(r['correct'] for r in rows),failures=sum(not r['correct'] for r in rows),
        median_ms=median(times),p95_ms=times[ceil(.95*len(times))-1],provider='local',model='extractive',
        tokens=None,rows=rows)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--min-recall',type=float,default=0)
    parser.add_argument('--min-correctness',type=float,default=0)
    args=parser.parse_args()
    corpus=json.loads((ROOT/'corpus.json').read_text())
    cases=json.loads((ROOT/'gold.json').read_text())
    base=Options(mode='hybrid')
    report={}
    for label,opts,profile in [('BM25',replace(base,mode='bm25'),'Medium'),('Dense',replace(base,mode='dense'),'Medium'),
        ('Hybrid',base,'Medium'),('Hybrid + reranking',replace(base,rerank=True),'Medium'),
        ('Parent context',replace(base,parent=True),'Medium'),('Without rewriting',replace(base,rewrite=False),'Medium'),
        ('Without correction',replace(base,corrective=False),'Medium')]+[(p,base,p) for p in PROFILES if p!='Medium']:
        try:
            report[label]=run(profile,opts,corpus,cases)
            print(label,report[label]['retrieval'],report[label]['failures'],flush=True)
        except ValueError as e:
            report[label]={'unavailable':str(e)}
    (ROOT/'results.json').write_text(json.dumps(report,indent=2))
    return int(any(r['retrieval']['recall']<args.min_recall or r['correctness']<args.min_correctness
                   for r in report.values() if 'retrieval' in r))


if __name__=='__main__':
    raise SystemExit(main())
