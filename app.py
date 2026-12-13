"""Read-only demonstration UI. Build the index separately before starting."""
import os
from pathlib import Path
from time import perf_counter
import numpy as np
import streamlit as st
from axiom.core import Dense, Retriever, load_chunks
from axiom.generate import generate

st.set_page_config(page_title="Axiom RAG", layout="wide")
st.title("Axiom RAG | Knowledge Intelligence")
st.caption("Read-only demo • public or explicitly authorized documents only")
root = Path(os.environ.get("AXIOM_INDEX", "data/index" if Path("data/index/chunks.json").exists() else "data/demo_index"))
if not (root / "chunks.json").exists():
    st.info("Build an index using build_index.py first. See README.")
    st.stop()

@st.cache_resource
def load(path, use_dense, version):
    chunks = load_chunks(path / "chunks.json")
    dense = Dense(chunks, np.load(path / "vectors.npy", allow_pickle=False)) if use_dense else None
    return Retriever(chunks, dense)

modes = ["bm25"] + (["dense", "hybrid"] if (root / "vectors.npy").exists() else [])
mode = st.sidebar.selectbox("Retrieval", modes)
providers = ["search"]
key = os.environ.get("GROQ_API_KEY")
# Cloud secrets may exist independently of a local secrets file.
if not key:
    try:
        key = st.secrets.get("GROQ_API_KEY")
    except (FileNotFoundError, KeyError):
        key = None
if key:
    providers.append("groq")
if os.environ.get("AXIOM_LOCAL_OLLAMA") == "1":
    providers.append("ollama")
provider = st.sidebar.selectbox("Answer mode", providers)
st.caption("Hosted generation sends the retrieved evidence and question to the provider. Citation IDs are checked, not factual entailment.")
question = st.text_input("Ask a question", max_chars=500)
if st.button("Search and answer") and question.strip():
    start = perf_counter()
    try:
        retriever = load(root, mode != "bm25", (root / "chunks.json").stat().st_mtime_ns)
        hits = retriever.search(question, mode=mode, k=5)
        retrieval_ms = (perf_counter() - start) * 1000
        answer = generate(question, hits, provider, api_key=key)
        st.write(answer)
        st.caption(f"Retrieval including initialization: {retrieval_ms:.0f} ms • Total: {(perf_counter()-start)*1000:.0f} ms")
        for i, (chunk, score) in enumerate(hits, 1):
            with st.expander(f"[S{i}] {chunk.source} — PDF page {chunk.page} | score {score:.4f}"):
                st.text(chunk.text)
    except Exception as error:
        st.error(f"Request failed ({type(error).__name__}). Check index, model availability and provider quota.")
