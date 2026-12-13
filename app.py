"""RAG Bridge local dashboard. Uploaded documents are never sent to a provider automatically."""
import os
import time
from pathlib import Path
import numpy as np
import requests
import streamlit as st
from axiom.core import Dense, Retriever, load_chunks
from axiom.generate import generate
from axiom.store import Store

st.set_page_config(page_title='RAG Bridge', layout='wide')
st.markdown('<style>.stApp {background:#101820;color:#e8f1f5} h1,h2,h3 {color:#dceff7} [data-testid="stSidebar"] {background:#17232d}</style>', unsafe_allow_html=True)
st.title('RAG BRIDGE')
st.caption('Enterprise Knowledge Intelligence Platform · Bridging Enterprise Knowledge and Artificial Intelligence')
store = Store()
mode = os.getenv('RAG_BRIDGE_MODE', 'all')
choices = {'ingest':['Knowledge Studio'], 'query':['AI Assistant', 'Retrieval Playground'], 'voice':['Voice Intelligence'], 'all':['Overview','Knowledge Studio','Retrieval Playground','AI Assistant','Voice Intelligence','Evaluation Lab','Model Registry','Architecture']}
page = st.sidebar.radio('Workspace', choices.get(mode, choices['all']))
read_only = os.getenv('RAG_BRIDGE_READ_ONLY', '0') == '1'
key = os.getenv('GROQ_API_KEY')
if not key:
    try:
        key = st.secrets.get('GROQ_API_KEY')
    except (FileNotFoundError, KeyError):
        pass
root = store.root if (store.root / 'chunks.json').exists() else Path('data/index') if Path('data/index/chunks.json').exists() else Path('data/demo_index')

@st.cache_resource(max_entries=2)
def retriever(path, version, dense):
    chunks = load_chunks(Path(path) / 'chunks.json')
    model = Dense(chunks, np.load(Path(path) / 'vectors.npy', allow_pickle=False)) if dense else None
    return Retriever(chunks, model)

def get_retriever(dense=False):
    return retriever(str(root), (root / 'chunks.json').stat().st_mtime_ns, dense)

def query(question, retrieval_mode, provider, k):
    start = time.perf_counter()
    hits = get_retriever(retrieval_mode != 'bm25').search(question, retrieval_mode, k)
    retrieval_ms = (time.perf_counter()-start)*1000
    start = time.perf_counter()
    try:
        answer = generate(question, hits, provider=provider, api_key=key)
        fallback = provider == 'search'
    except (requests.RequestException, ValueError, RuntimeError, KeyError, TypeError) as exc:
        st.warning(f'Generation unavailable ({type(exc).__name__}); showing evidence only.')
        answer = generate(question, hits, provider='search')
        fallback = True
    st.write(answer)
    st.caption(f'Retrieval {retrieval_ms:.1f} ms · Generation/fallback {(time.perf_counter()-start)*1000:.1f} ms · '+('Evidence-only' if fallback else 'Hosted generation; citation IDs checked, factual support not checked'))
    for i, (chunk, score) in enumerate(hits, 1):
        with st.expander(f'[S{i}] {chunk.source} · physical page {chunk.page} · score {score:.4f}'):
            st.text(chunk.text)
    if not hits:
        st.info('No matching evidence. Try another question or index documents.')
    return hits

if page == 'Overview':
    docs = store.documents()
    chunks = load_chunks(root / 'chunks.json') if (root / 'chunks.json').exists() else []
    a,b,c,d = st.columns(4)
    a.metric('Documents in managed store', len(docs)); b.metric('Indexed chunks', len(chunks)); c.metric('Vectors', 'Available' if (root/'vectors.npy').exists() else 'Not built'); d.metric('Groq', 'Configured' if key else 'Not configured')
    st.info(f'Active index: {root}. Pages and chunk counts are based on extracted text; image-only content may be missing.')
    st.write('Use Knowledge Studio to build a local index, then search it in AI Assistant. Hosted services are used only when selected.')
elif page == 'Knowledge Studio':
    st.subheader('Knowledge Studio')
    st.caption('PDF, TXT and Markdown; 25 MiB per file. Scanned pages, tables and images may not extract correctly. Files remain local.')
    if read_only:
        st.info('Read-only mode: ingestion and deletion are disabled.')
    else:
        uploads = st.file_uploader('Select documents', type=['pdf','txt','md'], accept_multiple_files=True)
        pasted = st.text_area('Or paste text', max_chars=200000)
        category = st.text_input('Category', 'General', max_chars=100)
        description = st.text_input('Description', max_chars=500)
        size = st.number_input('Words per chunk', min_value=2, max_value=2000, value=180)
        overlap = st.number_input('Overlap in words', min_value=0, max_value=1999, value=35)
        if st.button('Index selected documents'):
            inputs = [(f.name, f.getvalue()) for f in uploads]
            if pasted.strip(): inputs.append(('pasted.txt', pasted.encode('utf-8')))
            if not inputs: st.warning('Select a file or paste text.')
            for name, content in inputs:
                try:
                    with st.spinner(f'Extracting {name}…'):
                        doc = store.add(name, content, category, description, int(size), int(overlap))
                    st.success(f"Indexed {doc['name']}: {doc['chunks']} chunks on {doc['pages_with_text']} pages with text.")
                except Exception as exc:
                    st.error(f'{name}: {type(exc).__name__}: {exc}')
            retriever.clear()
        if st.button('Build semantic vectors'):
            try:
                chunks = store.chunks()
                if not chunks: raise ValueError('Index documents first')
                with st.spinner('Loading embedding model and building vectors; this can take several minutes.'):
                    count, dimensions = store.build_vectors()
                st.success(f'Built {count} vectors of dimension {dimensions}.')
                retriever.clear()
            except Exception as exc:
                st.error(f'Embedding failed ({type(exc).__name__}): {exc}')
    docs = store.documents()
    st.dataframe(docs, hide_index=True, width='stretch')
    if docs and not read_only:
        selected = st.selectbox('Document to remove', docs, format_func=lambda x: x['name']+' · '+x['id'][:8])
        if st.button('Remove selected document'):
            store.remove(selected['id']); retriever.clear(); st.rerun()
    chunks = store.chunks()
    if chunks:
        st.subheader('Chunk explorer')
        n = st.number_input('Chunk number', 1, len(chunks), 1)
        chunk = chunks[int(n)-1]
        st.caption(f'{chunk.source} · page {chunk.page} · {chunk.id} · {len(chunk.text.split())} words')
        st.text(chunk.text)
elif page in ('AI Assistant', 'Retrieval Playground', 'Voice Intelligence'):
    st.subheader(page)
    if not (root/'chunks.json').exists():
        st.warning('No index found. Run Pipeline 01 and index a document.'); st.stop()
    modes = ['bm25'] + (['dense','hybrid'] if (root/'vectors.npy').exists() else [])
    retrieval_mode = st.selectbox('Retrieval mode', modes)
    k = st.slider('Top K', 1, 10, 5)
    provider = st.selectbox('Answer mode', ['search'] + (['groq'] if key else []), format_func=lambda x: 'Evidence only' if x == 'search' else 'Groq hosted generation')
    if provider == 'groq': st.warning('Your question and retrieved passages will be sent to Groq when you submit.')
    if page == 'Voice Intelligence':
        st.caption('Push-to-talk: audio is sent to Groq only when Transcribe is clicked. No audio is deliberately saved by this app. Text-to-speech is not implemented.')
        audio = st.audio_input('Record a question')
        upload = st.file_uploader('Or upload audio', type=['wav','mp3','m4a','ogg','webm'])
        sound = audio or upload
        if sound: st.audio(sound)
        if st.button('Transcribe with Groq'):
            if not sound or not key: st.warning('Provide audio and configure GROQ_API_KEY.')
            elif sound.size > 20*1024*1024: st.warning('Audio exceeds 20 MiB.')
            else:
                try:
                    start = time.perf_counter()
                    response = requests.post('https://api.groq.com/openai/v1/audio/transcriptions', headers={'Authorization':f'Bearer {key}'}, files={'file':(sound.name, sound.getvalue(), sound.type)}, data={'model':'whisper-large-v3-turbo'}, timeout=60)
                    response.raise_for_status(); st.session_state['transcript'] = response.json()['text']
                    st.caption(f'Transcription {(time.perf_counter()-start)*1000:.1f} ms')
                except (requests.RequestException, KeyError, ValueError) as exc: st.error(f'Transcription failed: {type(exc).__name__}')
        question = st.text_area('Editable transcript', key='transcript', max_chars=2000)
    else:
        question = st.text_area('Question', max_chars=2000)
    if st.button('Search') and question.strip():
        try: query(question, retrieval_mode, provider, k)
        except Exception as exc: st.error(f'Search failed ({type(exc).__name__}): {exc}')
elif page == 'Evaluation Lab':
    st.info('Run `python run.py evaluate` for the existing four-question NASA seed. Results are exploratory; answer quality and refusal are not measured.')
elif page == 'Model Registry':
    st.write({'Embedding':'BAAI/bge-small-en-v1.5 (384 dimensions; optional CPU)', 'Generation':os.getenv('GROQ_MODEL','openai/gpt-oss-20b'), 'Speech recognition':'whisper-large-v3-turbo', 'Speech synthesis':'Not implemented', 'Provider availability':'Not verified'})
else:
    st.code('Documents → extraction → word chunks → BM25 / embeddings → rank fusion → evidence → optional hosted generation → citations')
    st.caption('Citation-ID validation checks references exist, not that claims are supported. This prototype has no authentication or tenant isolation.')
