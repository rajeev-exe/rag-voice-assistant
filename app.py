"""RAG Bridge local dashboard. Uploaded documents are never sent to a provider automatically."""
import os
import json
import resource
import shutil
import time
from pathlib import Path
import numpy as np
import requests
import streamlit as st
import streamlit.components.v1 as components
from axiom.core import Dense, Retriever, load_chunks
from axiom.generate import generate
from axiom.store import Store
from axiom.voice import transcribe_audio, speech_controls

st.set_page_config(page_title='RAG Bridge', layout='wide')
st.markdown('<style>.stApp {background:#101820;color:#e8f1f5} h1,h2,h3 {color:#dceff7} [data-testid="stSidebar"] {background:#17232d}</style>', unsafe_allow_html=True)
st.title('RAG BRIDGE')
st.caption('Enterprise Knowledge Intelligence Platform · Bridging Enterprise Knowledge and Artificial Intelligence')
store = Store()
mode = os.getenv('RAG_BRIDGE_MODE', 'all')
choices = {'ingest':['Knowledge Studio'], 'query':['AI Assistant', 'Retrieval Playground'], 'voice':['Voice Intelligence'], 'all':['Overview','Knowledge Studio','Pipeline Monitor','Retrieval Playground','AI Assistant','Voice Intelligence','Evaluation Lab','Model Registry','System Observatory','Architecture','Settings']}
page = st.sidebar.radio('Workspace', choices.get(mode, choices['all']))
read_only = os.getenv('RAG_BRIDGE_READ_ONLY', '0') == '1'
key = os.getenv('GROQ_API_KEY')
if not key:
    try:
        key = st.secrets.get('GROQ_API_KEY')
    except (FileNotFoundError, KeyError):
        pass
root = store.root if store.version() else Path('data/index') if Path('data/index/chunks.json').exists() else Path('data/demo_index')

@st.cache_resource(max_entries=2)
def retriever(path, version, dense):
    chunks = Store(path).chunks() if Path(path) == store.root else load_chunks(Path(path) / 'chunks.json')
    model = Dense(chunks, np.load(Path(path) / 'vectors.npy', allow_pickle=False)) if dense else None
    return Retriever(chunks, model)

def get_retriever(dense=False):
    version = store.version() if root == store.root else (root / 'chunks.json').stat().st_mtime_ns
    return retriever(str(root), version, dense)

def query(question, retrieval_mode, provider, k, document_ids=None):
    start = time.perf_counter()
    hits = get_retriever(retrieval_mode != 'bm25').search(question, retrieval_mode, k, document_ids=document_ids)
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
    st.session_state['last_answer'] = answer
    st.session_state['last_query'] = {'state':'Completed', 'retrieval_ms':retrieval_ms, 'generation_ms':(time.perf_counter()-start)*1000, 'mode':retrieval_mode, 'fallback':fallback}
    st.caption(f'Retrieval {retrieval_ms:.1f} ms · Generation/fallback {(time.perf_counter()-start)*1000:.1f} ms · '+('Evidence-only' if fallback else 'Hosted generation; citation IDs checked, factual support not checked'))
    for i, (chunk, score) in enumerate(hits, 1):
        with st.expander(f'[S{i}] {chunk.source} · physical page {chunk.page} · score {score:.4f}'):
            st.text(chunk.text)
    if not hits:
        st.info('No matching evidence. Try another question or index documents.')
    return hits

if page == 'Overview':
    docs = store.documents()
    chunks = store.chunks() if root == store.root else load_chunks(root / 'chunks.json') if (root / 'chunks.json').exists() else []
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
                    st.session_state['ingestion_status'] = f"Completed: {doc['name']} · {doc['chunks']} chunks"
                    st.success(f"Indexed {doc['name']}: {doc['chunks']} chunks on {doc['pages_with_text']} pages with text.")
                except Exception as exc:
                    st.error(f'{name}: {type(exc).__name__}: {exc}')
            retriever.clear()
        if st.button('Build semantic vectors'):
            try:
                chunks = store.chunks()
                if not chunks: raise ValueError('Index documents first')
                retriever.clear()  # Release a cached query model before loading the indexing model.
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
        needle = st.text_input('Filter chunks by source, page, ID or text').casefold()
        chunks = [c for c in chunks if needle in (c.source + ' ' + str(c.page) + ' ' + c.id + ' ' + c.text).casefold()]
        if not chunks:
            st.info('No chunks match the filter.'); st.stop()
        n = st.number_input('Chunk number', 1, len(chunks), 1)
        chunk = chunks[int(n)-1]
        st.caption(f'{chunk.source} · page {chunk.page} · {chunk.id} · {len(chunk.text.split())} words')
        st.text(chunk.text)
elif page in ('AI Assistant', 'Retrieval Playground', 'Voice Intelligence'):
    st.subheader(page)
    if not (root == store.root and store.version()) and not (root/'chunks.json').exists():
        st.warning('No index found. Run Pipeline 01 and index a document.'); st.stop()
    modes = ['bm25'] + (['dense','hybrid'] if (root/'vectors.npy').exists() else [])
    retrieval_mode = st.selectbox('Retrieval mode', modes)
    k = st.slider('Top K', 1, 10, 5)
    docs = store.documents() if root == store.root else []
    categories = sorted({d['category'] for d in docs})
    selected_categories = st.multiselect('Categories (empty means all)', categories)
    scoped_docs = [d for d in docs if not selected_categories or d['category'] in selected_categories]
    selected_docs = st.multiselect('Documents (empty means all in category)', scoped_docs, format_func=lambda d: d['name'] + ' · ' + d['category'])
    document_ids = [d['id'] for d in (selected_docs or scoped_docs)] if docs else None
    provider = st.selectbox('Answer mode', ['search'] + (['groq'] if key else []), format_func=lambda x: 'Evidence only' if x == 'search' else 'Groq hosted generation')
    if provider == 'groq': st.warning('Your question and retrieved passages will be sent to Groq when you submit.')
    if page == 'Voice Intelligence':
        st.caption('Push-to-talk: audio is sent to Groq only when Transcribe is clicked. Browser speech synthesis availability and processing depend on browser and voice settings.')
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
                    st.session_state['transcript'] = transcribe_audio(sound.getvalue(), sound.name, sound.type, key)
                    st.session_state['voice_status'] = {'state':'Transcribed', 'transcription_ms':(time.perf_counter()-start)*1000}
                    st.caption(f"Transcription {st.session_state['voice_status']['transcription_ms']:.1f} ms")
                except (requests.RequestException, KeyError, ValueError) as exc: st.error(f'Transcription failed: {type(exc).__name__}')
        question = st.text_area('Editable transcript', key='transcript', max_chars=2000)
    else:
        question = st.text_area('Question', max_chars=2000)
    if st.button('Search') and question.strip():
        try: query(question, retrieval_mode, provider, k, document_ids)
        except Exception as exc: st.error(f'Search failed ({type(exc).__name__}): {exc}')
    if page == 'Voice Intelligence' and st.session_state.get('last_answer'):
        components.html(speech_controls(st.session_state['last_answer']), height=55)

elif page == 'Pipeline Monitor':
    st.subheader('Pipeline Monitor')
    for title, state in [('01 · Ingestion', st.session_state.get('ingestion_status', 'Not run in this session')), ('02 · Intelligence', st.session_state.get('last_query', 'Not run in this session')), ('03 · Voice', st.session_state.get('voice_status', 'Not run in this session'))]:
        with st.container(border=True):
            st.write(title)
            st.write(state)
elif page == 'System Observatory':
    st.subheader('System Observatory')
    mem = {}
    for line in Path('/proc/meminfo').read_text().splitlines():
        name, _, value = line.partition(':')
        if name in ('MemTotal', 'MemAvailable'): mem[name] = int(value.split()[0]) / 1024
    a,b,c = st.columns(3)
    a.metric('System RAM', f"{mem.get('MemTotal',0):.0f} MiB")
    b.metric('Available RAM', f"{mem.get('MemAvailable',0):.0f} MiB")
    c.metric('Process peak RSS', f"{resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024:.1f} MiB")
    disk = shutil.disk_usage('.')
    st.caption(f'Disk free: {disk.free/1024**3:.1f} GiB · Peak RSS is not current process memory.')
elif page == 'Settings':
    st.subheader('Settings')
    st.write({'Read-only':read_only, 'Active index':str(root), 'Groq key':'configured' if key else 'not configured', 'Default chunk size':180, 'Default overlap':35})
    st.caption('Configuration is supplied via environment variables. Credentials are never displayed.')
elif page == 'Evaluation Lab':
    st.subheader('Evaluation Lab')
    st.info('Page-level retrieval results are exploratory. The labels are incomplete; answer quality and refusal are not measured.')
    result_path = Path('eval/latest_results.json')
    if result_path.exists():
        result = json.loads(result_path.read_text(encoding='utf-8'))
        st.caption(result['description'])
        rows = [{'mode':name, 'n':value['sample_count'], 'hit@1':value['page_hit_at_1'], 'hit@3':value['page_hit_at_3'], 'hit@5':value['page_hit_at_5'], 'MRR@5':value['mrr_at_5'], 'median ms':value['median_ms']} for name,value in result['results'].items()]
        st.dataframe(rows, hide_index=True, width='stretch')
    else:
        st.info('Run `python run.py evaluate` to produce measurements.')
elif page == 'Model Registry':
    st.write({'Embedding':'BAAI/bge-small-en-v1.5 (384 dimensions; optional CPU)', 'Generation':os.getenv('GROQ_MODEL','openai/gpt-oss-20b'), 'Speech recognition':'whisper-large-v3-turbo', 'Speech synthesis':'Browser speechSynthesis (browser dependent; unverified)', 'Provider availability':'Not verified'})
else:
    st.code('Documents → extraction → word chunks → BM25 / embeddings → rank fusion → evidence → optional hosted generation → citations')
    st.caption('Citation-ID validation checks references exist, not that claims are supported. This prototype has no authentication or tenant isolation.')
