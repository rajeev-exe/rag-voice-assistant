# Python code walkthrough

Connect the code to inputs, outputs and failure handling.



Read the existing detailed reference: [Python code walkthrough](../docs/PYTHON_CODE_WALKTHROUGH.md). Relevant code: `axiom/core.py, axiom/store.py, axiom/routing.py`.

**Practical exercise:** Trace Store.add and its snapshot update.

**Interview question:** Why are a dataclass and context manager useful here?

Follow one question through the debugger or by reading the functions in order.

1. In [app.py](../app.py), find `perform_query`. Check the retrieval question after the short follow-up heuristic runs. Inspect the document IDs in the scope.
2. In [core.py](../axiom/core.py), follow `Retriever.search`. Each internal result is an integer row index and a score. This is where the BM25 and dense lists are filtered and fused. The return value contains Chunk objects so downstream code can see the source and page.
3. Return to `perform_query`. Inspect the five candidates before local reranking and the three or fewer selected after filtering. Keeping the selected order stable is necessary because the router assigns S1, S2 and S3 from that order.
4. In [routing.py](../axiom/routing.py), follow `answer` through the no-hits branch, the disabled-inference branch and a successful provider response. Locate the check that rejects an out-of-range citation.
5. Back in the UI, `render_message` reads the saved answer and evidence. [excerpts.py](../axiom/excerpts.py) prepares display text. Downloaded sources retain the original chunk text so the reader can audit cleanup.
