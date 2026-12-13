# Axiom RAG — interview starter

A small CPU-first document intelligence prototype. The existing design blueprint and NASA Systems Engineering Handbook are inputs; raw PDFs are deliberately not included in this repository. This is not a production service.

## Quick start (Fedora, Python 3.11 or 3.12 recommended)

```bash
python3 --version
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python build_index.py data/demo_it_policy.txt
python -m streamlit run app.py --server.address 127.0.0.1
```

The UI starts in evidence-only mode without an API key. The local handbook is at `doc/nasa_systems_engineering_handbook.pdf`. Stop the UI and build its index with:

```bash
python build_index.py doc/nasa_systems_engineering_handbook.pdf data/demo_it_policy.txt
python -m eval.run
```

For semantic and hybrid search, stop the UI, install the optional dependencies and rebuild the index (model downloads on first run):

```bash
python -m pip install -r requirements-dense.txt
python build_index.py doc/nasa_systems_engineering_handbook.pdf data/demo_it_policy.txt --dense
python -m eval.run --mode dense
python -m eval.run --mode hybrid
```

For hosted generation use a Groq Free plan key, never in Git. Use Bash to enter it without putting the value into shell history:

```bash
read -rsp 'Groq key: ' GROQ_API_KEY; echo
export GROQ_API_KEY
export GROQ_MODEL=openai/gpt-oss-20b
python -m streamlit run app.py --server.address 127.0.0.1
```

Select `groq` in Answer mode. Confirm the model and quota in your account. Only send authorized/public passages. If you already have Ollama installed and have adequate spare memory, `ollama pull qwen2.5:1.5b` then `AXIOM_LOCAL_OLLAMA=1 python -m streamlit run app.py --server.address 127.0.0.1` enables an optional local provider (not tested here).

## Free cloud demo

Push the code to your GitHub repository, then deploy `app.py` in Streamlit Community Cloud. The repository contains a tiny prebuilt synthetic policy index at `data/demo_index` used when no private local index exists. No model download or key is needed for the evidence-only demo. For a private hosted LLM demo, add `GROQ_API_KEY` to Streamlit app secrets and restrict access. Do not expose a public endpoint with an unrestricted API key. To demo NASA publicly, check redistribution rights first, generate a separate index of authorized documents, commit only that authorized index, and set `AXIOM_INDEX` to its path via the deployment environment or change the default fallback path. Do not force-add a private local index. Free services sleep or impose quotas. Do not enable billing.

## How it works

- `axiom/core.py`: page-aware text extraction, overlapping word windows, BM25 (lexical ranking), optional FastEmbed 384-dimensional vectors, cosine search, and reciprocal rank fusion (RRF). NumPy is a simple exact search baseline, not a vector database.
- `axiom/generate.py`: hosted and local HTTP provider adapters; evidence-only fallback; generation prompt and citation-ID validation.
- `build_index.py`: offline ingestion and local persistence. Rebuild rather than append; content hashes deduplicate identical chunks.
- `app.py`: read-only Streamlit UI. No arbitrary user file uploads in the cloud demo.
- `eval/`: four manually specified NASA questions, reference answers and page labels, and a page-recall evaluation CLI. This tiny seed is not a sufficient test set.

## Actual verification in the authoring environment

Six unit tests passed. The 297-page NASA PDF produced 911 chunks (180 words, 35 overlap). On the four-question seed, BM25 mean page recall@5 = 0.50, median retrieval ~11 ms on the authoring environment (not the laptop, excludes parsing/generation). Questions 1 and 2 missed their annotated reference pages; questions 3 and 4 retrieved their annotated pages. Other relevant pages may exist; expand gold labels after inspection. No hosted LLM, embedding model, Streamlit UI or deployment was executed here. The dense and generation adapters must be verified in the target environment.

## Limitations / next milestones

Text extraction is not layout-aware; no OCR, table/figure understanding or section-aware chunking. Citation-ID validation cannot verify factual entailment or fully prevent prompt injection. Refusal is not calibrated yet. No persistent cloud database, tenant isolation, login, rate limiting, voice or FastAPI endpoints. Exact vector search is appropriate for the small corpus; evaluate Qdrant before migrating. Pin verified dependency versions before a release. Create 20 labelled questions for the interview and 40–60 for a more meaningful benchmark; include unanswerable questions and report answer faithfulness, source correctness, refusal and latency. Use NASA handbook sections 2.4, 4.1–4.4, 5.3–5.4 and 6.4–6.8 to guide requirements, trade studies, verification/validation and risk management.
