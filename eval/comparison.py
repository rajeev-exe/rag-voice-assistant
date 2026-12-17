"""Explicit provider experiment. Inputs are constructed exclusively from synthetic fixtures."""
import json
from time import perf_counter
from axiom.core import Chunk, Retriever, ANSWER_CONTEXT_CHARS
from axiom.routing import generate_events
from .lab import ROOT


def comparison(case_id, position):
    cases=json.loads((ROOT/'gold.json').read_text())
    item=next((c for c in cases if c['id']==case_id and c['relevant_document_ids']),None)
    if item is None: raise ValueError("Choose a labelled factual case")
    docs=json.loads((ROOT/'corpus.json').read_text())
    corpus=[Chunk(k,k,1,v) for k,v in docs.items()]
    target=next(c for c in corpus if c.id==item['relevant_document_ids'][0])
    corpus.remove(target)
    corpus.insert({'beginning':0,'middle':len(corpus)//2,'end':len(corpus)}[position],target)
    hits=Retriever(corpus).search(item['question'])
    rows=[]
    for mode,ctx in [('Plain LLM',[]),('Long context',[(c,0.) for c in corpus]),('Retrieved context',hits)]:
        if sum(len(c.text) for c,_ in ctx)>ANSWER_CONTEXT_CHARS:
            rows.append(dict(mode=mode,error='Context exceeds budget'))
            continue
        start=perf_counter()
        gen=generate_events(item['question'],ctx,False,plain_comparison=mode=='Plain LLM')
        try:next(gen)
        except StopIteration as end:answer,trace=end.value
        rows.append(dict(mode=mode,answer=answer if trace['actual_provider'] else None,
            evidence=[c.id for c,_ in ctx],provider=trace['actual_provider'],model=trace['actual_model'],
            latency_ms=round((perf_counter()-start)*1000,1),usage=trace.get('usage'),
            correct=all(s.casefold() in answer.casefold() for s in item['required']) if trace['actual_provider'] else None))
    return {'question':item['question'],'position':position,'modes':rows}
