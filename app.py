"""RAG Bridge: local-first knowledge, conversation and voice workspaces."""
import json
import os
import resource
import time
from pathlib import Path
import numpy as np
import requests
import streamlit as st
import streamlit.components.v1 as components
from axiom.config import PROFILES, enabled, load_env
from axiom.core import Dense, Retriever, load_chunks
from axiom.routing import answer
from axiom.store import Store
from axiom.voice import speech_controls, transcribe_audio

load_env()
st.set_page_config(page_title='RAG Bridge — Voice Assistant', page_icon='◈', layout='wide')
st.markdown('''<style>
.stApp{background:#101012;color:#f4f4f5} [data-testid="stHeader"]{background:#101012}
.block-container{max-width:1180px;padding-top:1.4rem;padding-bottom:4rem}
h1,h2,h3{color:#f4f4f5;letter-spacing:-.035em} p{color:#c4c4cb}
[data-testid="stSidebar"]{background:#18181b} [data-testid="stExpander"], [data-testid="stVerticalBlockBorderWrapper"]{border-color:#343438;border-radius:16px;background:#18181b}
.stButton>button[kind="primary"],.stDownloadButton>button{background:#ff7133;border:0;color:#101012;border-radius:12px;font-weight:650}
.stButton>button{border-radius:12px;border-color:#343438} [data-testid="stFileUploader"]{background:#18181b;border:1px dashed #705044;padding:18px;border-radius:18px}
[data-testid="stChatMessage"]{background:#18181b;border:1px solid #2f2f33;border-radius:18px}
[data-testid="stSegmentedControl"] button[aria-checked="true"]{color:#ff934f;border-color:#ff7133}
.bridge-kicker{color:#ff934f;font-size:.72rem;letter-spacing:.19em;font-weight:700;text-transform:uppercase}
.bridge-title{font-size:clamp(2.2rem,5vw,4rem);font-weight:750;letter-spacing:-.055em;line-height:1.07;color:#f4f4f5}
.bridge-orb{width:140px;height:140px;margin:22px auto;border-radius:50%;background:radial-gradient(circle at 35% 30%,#ffc391,#ff7133 35%,#8d2c16 68%,#251713);box-shadow:0 0 55px #ff71334a}
@media (prefers-reduced-motion:reduce){*,*:before,*:after{animation-duration:.01ms!important;transition-duration:.01ms!important}}
</style>''', unsafe_allow_html=True)
store=Store()
mode=os.getenv('RAG_BRIDGE_MODE','all')
read_only=os.getenv('RAG_BRIDGE_READ_ONLY','0') == '1'
pages=['Knowledge Studio','AI Assistant','Voice Intelligence']
initial={'ingest':'Knowledge Studio','query':'AI Assistant','voice':'Voice Intelligence','all':'Knowledge Studio'}.get(mode,'Knowledge Studio')
if 'workspace' not in st.session_state: st.session_state.workspace=initial
if 'messages' not in st.session_state: st.session_state.messages=[]
if 'active_scope' not in st.session_state: st.session_state.active_scope=[]

def switch_to(name): st.session_state.workspace=name

left,right=st.columns([4,1],vertical_alignment='center')
with left:
    st.markdown('<span class="bridge-kicker">◈ RAG BRIDGE — VOICE ASSISTANT</span>',unsafe_allow_html=True)
    st.caption('Your Knowledge. Connected. Conversational.')
with right:
    docs=store.documents()
    st.caption(f"● {'Knowledge ready' if docs else 'No knowledge yet'} · {len(docs)} documents")
page=st.segmented_control('Workspace',pages,key='workspace',label_visibility='collapsed') or initial
root=store.root if store.version() else Path('data/index') if Path('data/index/chunks.json').exists() else Path('data/demo_index')

@st.cache_resource(max_entries=2)
def get_retriever(path,version,use_dense):
    chunks=Store(path).chunks() if Path(path)==store.root else load_chunks(Path(path)/'chunks.json')
    dense=Dense(chunks,np.load(Path(path)/'vectors.npy',allow_pickle=False)) if use_dense else None
    return Retriever(chunks,dense)

def model_ready(): return store.vectors_valid() if root == store.root else (root/'vectors.npy').exists()
def retrieve(question,scope):
    use_dense=model_ready()
    version=store.version() if root==store.root else (root/'chunks.json').stat().st_mtime_ns
    retriever=get_retriever(str(root),version,use_dense)
    return retriever.search(question,'hybrid' if use_dense else 'bm25',5,document_ids=scope)

def perform_query(question):
    query=question.strip()[:2000]
    previous=[m['text'] for m in st.session_state.messages if m['role']=='user']
    retrieval_query=query
    if previous and (query.lower().startswith(('explain that','what about','how is it','how does it','why is it','and '))):
        retrieval_query=previous[-1][:500]+' '+query
    st.session_state.messages.append({'role':'user','text':query})
    started=time.perf_counter()
    scope=st.session_state.active_scope or None
    with st.status('Searching your knowledge…',expanded=False) as status:
        hits=retrieve(retrieval_query,scope)
        retrieval_ms=(time.perf_counter()-started)*1000
        st.write(f'Found {len(hits)} passages.')
        status.update(label='Preparing your answer…',state='running')
        generated=time.perf_counter()
        # The prior user question is supplied only for explicit, short follow-ups.
        response,trace=answer(retrieval_query,hits)
        trace.update({'retrieval_ms':round(retrieval_ms,1),'generation_ms':round((time.perf_counter()-generated)*1000,1), 'strategy':'hybrid' if model_ready() else 'BM25','passages':len(hits)})
        status.update(label='Search complete',state='complete')
    st.session_state.messages.append({'role':'assistant','text':response,'evidence':[(c.source,c.page,c.text,float(score)) for c,score in hits], 'trace':trace})
    st.session_state.messages=st.session_state.messages[-20:]
    st.session_state.last_trace=trace

def render_message(message):
    with st.chat_message(message['role']):
        st.write(message['text'])
        trace=message.get('trace')
        if trace:
            st.caption(('Evidence only' if trace['fallback'] else f"{trace['actual_provider']} · {trace['actual_model']}")+' · citation IDs do not prove factual support')
        if message.get('evidence'):
            with st.expander('Sources · '+str(len(message['evidence']))):
                for i,(source,pg,text,score) in enumerate(message['evidence'],1):
                    st.markdown(f'**[S{i}] {source} · physical page {pg}**')
                    st.text(text)

def scope_selector():
    docs=store.documents() if root==store.root else []
    if not docs: return
    mapping={d['id']:d['name'] for d in docs}
    valid=[x for x in st.session_state.active_scope if x in mapping]
    st.session_state.active_scope=valid
    st.multiselect('Search within documents · leave empty for all', list(mapping), format_func=lambda item:mapping[item], key='active_scope')

if page=='Knowledge Studio':
    st.markdown('<div class="bridge-kicker">01 / KNOWLEDGE STUDIO</div><div class="bridge-title">Transform your documents<br>into intelligence.</div>',unsafe_allow_html=True)
    st.write("Upload your organization's knowledge. RAG Bridge makes it searchable for your AI assistant.")
    if read_only: st.info('This workspace is read-only.')
    else:
        uploads=st.file_uploader('Drop documents here or browse files',type=['pdf','txt','md'],accept_multiple_files=True,help='PDF, TXT and Markdown · 25 MiB maximum per file.')
        profile=st.select_slider('Processing intensity',options=list(PROFILES),value='Medium',help='Higher intensity uses smaller segments and can take longer. Accuracy is not guaranteed.')
        st.caption('Profiles apply to newly uploaded documents. Existing indexes are not silently changed.')
        if st.button('Prepare knowledge',type='primary',disabled=not uploads):
            start=time.perf_counter(); total_chunks=0; completed=0
            stage=st.empty(); progress=st.progress(0, text='Preparing documents')
            for file in uploads:
                def on_progress(event):
                    if event['stage']=='extraction':
                        done=event['page']; total=event['total_pages']; elapsed=time.perf_counter()-start
                        remaining=(elapsed/done*(total-done)) if done>=3 else None
                        eta=f' · estimated {remaining:.0f}s remaining for current document' if remaining is not None and len(uploads)==1 else ''
                        progress.progress(done/total,text=f"{file.name} · page {done}/{total} · {event['chunks']} segments{eta}")
                    else: stage.info(f"Indexed {event['chunks']} segments from {file.name}.")
                try:
                    size,overlap=PROFILES[profile]
                    doc=store.add(file.name,file.getvalue(),size=size,overlap=overlap,profile=profile,on_progress=on_progress)
                    total_chunks+=doc['chunks']; completed+=1
                except Exception as exc:
                    st.error(f'{file.name}: {type(exc).__name__}: {exc}')
            if completed:
                get_retriever.clear()
                with st.spinner('Building local semantic representations…'):
                    try:
                        def embedding_progress(event):
                            progress.progress(event['completed']/event['total'], text=f"Semantic representations · {event['completed']}/{event['total']} segments")
                        count,dimensions=store.build_vectors(on_progress=embedding_progress)
                        st.success(f'Your knowledge is ready. {completed} documents · {total_chunks} new segments · {time.perf_counter()-start:.1f}s · {count} vectors ({dimensions} dimensions).')
                    except Exception as exc:
                        st.warning(f'Lexical search is ready. Semantic indexing failed ({type(exc).__name__}); retry from Developer Observatory.')
                get_retriever.clear()
                a,b=st.columns(2)
                a.button('Ask your documents',on_click=switch_to,args=('AI Assistant',),type='primary')
                b.button('Start a voice conversation',on_click=switch_to,args=('Voice Intelligence',))
            st.caption('Scanned pages, tables and diagrams may not be extracted correctly. Progress counts reflect actual extraction and embedding events.')
    st.divider(); st.subheader('Knowledge library')
    docs=store.documents()
    if not docs: st.info('Your library is empty. Add a document to get started.')
    for d in docs:
        with st.container(border=True):
            a,b=st.columns([5,1])
            a.markdown(f"**{d['name']}**  ")
            a.caption(f"{Path(d['name']).suffix.upper().lstrip('.') or 'TEXT'} · {d.get('created_at','')[:10]} · {d.get('size_bytes',0)/1024:.0f} KiB · Searchable")
            if not read_only:
                with b.popover('Manage'):
                    st.caption('Remove this document from the searchable knowledge base?')
                    if st.button('Confirm removal',key='remove-'+d['id']):
                        store.remove(d['id']); get_retriever.clear(); st.rerun()

elif page=='AI Assistant':
    st.markdown('<div class="bridge-kicker">02 / AI ASSISTANT</div>',unsafe_allow_html=True)
    st.header('What would you like to understand?')
    scope_selector()
    if not st.session_state.messages:
        st.caption('Ask about the documents in your knowledge library. Answers and sources appear here.')
    for message in st.session_state.messages: render_message(message)
    question=st.chat_input('Ask anything about your knowledge base...',max_chars=2000)
    if question:
        try: perform_query(question); st.rerun()
        except Exception as exc: st.error(f'Search failed ({type(exc).__name__}). Check the local index in Developer Observatory.')
    a,b=st.columns(2)
    if a.button('New conversation'): st.session_state.messages=[]; st.rerun()
    b.button('◉  Voice conversation',on_click=switch_to,args=('Voice Intelligence',))

else:
    st.markdown('<div class="bridge-kicker">03 / VOICE INTELLIGENCE</div>',unsafe_allow_html=True)
    st.header('A conversation with your knowledge.')
    st.markdown('<div class="bridge-orb" aria-hidden="true"></div>',unsafe_allow_html=True)
    st.caption('Ready · Push-to-talk recording. The orb is decorative, not audio-reactive.')
    scope_selector()
    st.info('Recording remains local until you choose Transcribe. Groq processes submitted audio externally. Live interim transcription is not available in this version.')
    sound=st.audio_input('Record a question')
    upload=st.file_uploader('Or choose a recording',type=['wav','mp3','m4a','ogg','webm'])
    sound=sound or upload
    if sound: st.audio(sound)
    if st.button('Transcribe recording'):
        if not enabled('ALLOW_GROQ_AUDIO'): st.warning('Enable ALLOW_GROQ_AUDIO in .env after reviewing Groq data handling.')
        elif not sound or not os.getenv('GROQ_API_KEY'): st.warning('Provide a recording and configure a Groq key.')
        else:
            try:
                t=time.perf_counter(); st.session_state.transcript=transcribe_audio(sound.getvalue(),sound.name,sound.type,os.environ['GROQ_API_KEY'])
                st.session_state.voice_ms=round((time.perf_counter()-t)*1000,1)
            except (requests.RequestException,ValueError,KeyError) as exc: st.error(f'Transcription failed ({type(exc).__name__}).')
    transcript=st.text_area('Transcript · editable',key='transcript',max_chars=2000)
    if st.button('Ask your knowledge',type='primary',disabled=not transcript.strip()):
        try: perform_query(transcript); st.rerun()
        except Exception as exc: st.error(f'Search failed ({type(exc).__name__}).')
    if st.session_state.messages:
        last=next((m for m in reversed(st.session_state.messages) if m['role']=='assistant'),None)
        if last:
            render_message(last)
            spoken=last['text'] if not last['trace']['fallback'] else 'Evidence was found. Please read the retrieved passages on screen.'
            components.html(speech_controls(spoken),height=60)
            st.caption('Play and stop use your browser’s speech synthesis. Browser support and voice processing vary.')

with st.expander('◌  Developer Observatory'):
    st.caption('Local prototype · no authentication or tenant isolation · source IDs do not prove factual support')
    a,b,c=st.columns(3)
    a.metric('Documents',len(store.documents())); b.metric('Segments',len(store.chunks())); c.metric('Peak process RSS',f'{resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024:.0f} MiB')
    st.write({'embedding':'BAAI/bge-small-en-v1.5','dimensions':384,'semantic_index':'present' if model_ready() else 'not built','external_inference':'authorized' if enabled('ALLOW_EXTERNAL_INFERENCE') else 'disabled','groq_key':'configured' if os.getenv('GROQ_API_KEY') else 'not configured','openrouter_key':'configured' if os.getenv('OPENROUTER_API_KEY') else 'not configured'})
    if st.session_state.get('last_trace'): st.json(st.session_state.last_trace)
    results=Path('eval/latest_results.json')
    if results.exists():
        with st.expander('Exploratory retrieval evaluation'):
            payload=json.loads(results.read_text())
            st.caption(payload['description'])
            st.dataframe([{'mode':name,'n':x['sample_count'],'hit@5':x['page_hit_at_5'],'MRR@5':x['mrr_at_5'],'median ms':x['median_ms']} for name,x in payload['results'].items()],hide_index=True)
    if not read_only and st.button('Rebuild semantic index'):
        try:
            get_retriever.clear()
            with st.spinner('Building semantic index…'): count,dim=store.build_vectors()
            get_retriever.clear(); st.success(f'Built {count} vectors of dimension {dim}.')
        except Exception as exc: st.error(f'Index build failed ({type(exc).__name__}).')
