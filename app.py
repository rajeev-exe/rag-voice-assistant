"""RAG Bridge: local-first knowledge, conversation and voice workspaces."""
import base64
import json
import os
import resource
import threading
import time
from pathlib import Path
import streamlit as st
st.set_page_config(page_title='RAG Bridge — Voice Assistant', page_icon='◈', layout='wide')
startup=st.empty()
if 'workspace' not in st.session_state:
    startup.info('Loading RAG Bridge · opening the local workspace…')
import numpy as np
import requests
import streamlit.components.v1 as components
from axiom.config import PROFILES, cloud_authorized, enabled, load_env
from axiom.core import Dense, Retriever, load_chunks, select_evidence
from axiom.chat_component import chat_composer
from axiom.dictation import dictation_hints
from axiom.voice_component import voice_component
from axiom.excerpts import excerpts, terms, numeric_disagreements
import html
import re
from axiom.routing import answer, fallback_reason
from axiom.generate import REFUSAL
from axiom.store import Store
from axiom.voice import speech_controls, transcribe_audio
from axiom.reader import FILES as READER_FILES, read_document
from axiom.inspection import shared_boundary, chunk_length_histogram

load_env()
st.markdown('''<style>
.stApp{background:radial-gradient(circle at 50% -20%,#3D281F 0,#101011 42%,#101011 100%);color:#F5F5F5}
[data-testid="stHeader"],#MainMenu,footer{visibility:hidden;height:0}
.block-container{max-width:1180px;padding-top:6.8rem;padding-bottom:5rem}
h1,h2,h3{color:#f4f4f5;letter-spacing:-.035em} p{color:#c4c4cb}
[data-testid="stSidebar"]{background:#18181b}
[data-testid="stExpander"],[data-testid="stVerticalBlockBorderWrapper"]{border-color:#343438;border-radius:18px;background:rgba(24,24,27,.86);box-shadow:0 16px 42px #00000024}
.stButton>button,.stDownloadButton>button{border-radius:12px;border-color:#343438;background:#1d1d21;color:#f4f4f5;transition:transform .18s,border-color .18s,background .18s}
.stButton>button:hover{transform:translateY(-1px);border-color:#FF7133}
.stButton>button[kind="primary"],.stDownloadButton>button{background:#FF7133;border:0;color:#101011;font-weight:700;box-shadow:0 8px 26px #FF713329}
[data-testid="stFileUploader"]{background:rgba(32,32,35,.72);border:1px dashed #343438;padding:28px;border-radius:22px}
[data-testid="stChatMessage"]{background:rgba(24,24,27,.88);border:1px solid #2f2f33;border-radius:18px}
[data-testid="stChatInput"] textarea{border-radius:18px!important;border-color:#343438!important;background:#18181b!important}
[data-testid="stFileUploaderDropzone"]{background:#171719!important;border-color:#343438!important;color:#F5F5F5!important}
[data-testid="stFileUploaderDropzoneInstructions"]{color:#a1a1aa!important}
[data-testid="stFileUploaderDropzone"] button{background:#FF7133!important;border:0!important;color:#101011!important}
.bridge-nav{position:fixed;top:18px;left:50%;transform:translateX(-50%);z-index:1000;width:min(1120px,calc(100vw - 32px));height:66px;display:grid;grid-template-columns:210px 1fr 210px;align-items:center;padding:7px 10px 7px 17px;border:1px solid #ffffff14;border-radius:18px;background:rgba(24,24,27,.82);box-shadow:0 16px 50px #00000055;backdrop-filter:blur(22px)}
.bridge-brand,.bridge-nav a{color:#f4f4f5;text-decoration:none}
.bridge-brand{display:flex;align-items:center;gap:9px;font-weight:750;letter-spacing:-.025em}
.bridge-brand-mark{display:grid;place-items:center;width:27px;height:27px;border-radius:9px;background:#FF7133;color:#101011;font-size:.9rem}
.bridge-links{position:relative;height:52px;display:grid;grid-template-columns:repeat(3,1fr);align-items:center;border-radius:14px;background:#10101266}
.bridge-link{position:relative;z-index:2;display:grid;place-items:center;height:52px;color:#a1a1aa;font-size:.84rem;font-weight:650;transition:color .18s}
.bridge-link:hover,.bridge-link.active{color:#f4f4f5}
.bridge-indicator{position:absolute;z-index:1;left:0;bottom:5px;width:33.333%;height:2px;border-radius:2px;background:#FF7133;transform:translateX(calc(var(--active-index)*100%));transition:transform .32s cubic-bezier(.22,.8,.2,1)}
.bridge-meta{display:flex;justify-content:flex-end;align-items:center;gap:10px}
.bridge-ready{color:#a1a1aa;font-size:.72rem;white-space:nowrap}
.bridge-ready b{color:#34d399;font-weight:650}
.bridge-observatory{display:grid;place-items:center;width:38px;height:38px;border:1px solid #343438;border-radius:12px;color:#a1a1aa!important;font-size:1rem}
.bridge-observatory.active{color:#FF9A62!important;border-color:#FF7133}
.bridge-mobile-observatory{display:none!important}
.bridge-kicker{color:#FF9A62;font-size:.72rem;letter-spacing:.19em;font-weight:700;text-transform:uppercase}
.bridge-title{font-size:clamp(2.35rem,5vw,4.25rem);font-weight:750;letter-spacing:-.06em;line-height:1.04;color:#f4f4f5}
.bridge-subtitle{max-width:720px;color:#a1a1aa;font-size:1.05rem;line-height:1.65}
.bridge-card{padding:22px;border:1px solid #343438;border-radius:20px;background:rgba(24,24,27,.72);box-shadow:0 18px 48px #00000022}
.bridge-orb{width:150px;height:150px;margin:28px auto;border-radius:50%;background:radial-gradient(circle at 35% 30%,#FF9A62,#FF7133 35%,#3D281F 68%,#171719);box-shadow:0 0 65px #FF713347;animation:bridge-breathe 3.4s ease-in-out infinite}
@keyframes bridge-breathe{50%{transform:scale(1.035);box-shadow:0 0 82px #FF713355}}
@media(max-width:760px){
 .block-container{padding-top:7.6rem}
 .bridge-nav{top:10px;width:calc(100vw - 20px);grid-template-columns:1fr;height:auto;padding:8px}
 .bridge-brand,.bridge-meta{display:none}
 .bridge-links{height:48px;grid-template-columns:repeat(4,1fr)}
 .bridge-mobile-observatory{display:grid!important}
 .bridge-indicator{width:25%}
 .bridge-link{height:48px;font-size:.74rem}
}
@media(prefers-reduced-motion:reduce){*,*:before,*:after{animation-duration:.01ms!important;transition-duration:.01ms!important}}
@supports(backdrop-filter:blur(12px)){[data-testid="stChatMessage"],.bridge-card{background:rgba(32,32,35,.76);backdrop-filter:blur(12px)}}
@keyframes bridge-reveal{from{opacity:.1;transform:translateY(6px)}to{opacity:1;transform:none}}
.bridge-step,.bridge-sample{animation:bridge-reveal .28s ease-out both;background:#202023;border:1px solid #343438;border-radius:10px;padding:8px 12px;margin:5px 0}
[data-testid="stProgress"] [role="progressbar"]>div{transition:width .25s ease}
a:focus-visible,button:focus-visible{outline:3px solid #FF9A62;outline-offset:2px}
.bridge-nav{display:none!important}
.block-container{max-width:920px;padding-top:2rem;padding-bottom:130px}
[data-testid="stStatusWidget"]{display:none}
[data-testid="stChatMessage"]{background:transparent!important;border:0!important;box-shadow:none!important;padding:0!important}
[data-testid="stChatMessage"]>div{padding:0!important}
iframe[title^="axiom.chat_component"]{position:fixed!important;left:50%!important;bottom:18px!important;transform:translateX(-50%)!important;width:min(880px,calc(100vw - 32px))!important;z-index:1000!important}
iframe[title^="axiom.voice_component"]{position:fixed!important;inset:0!important;width:100vw!important;height:100vh!important;z-index:2000!important;border:0!important}
@media(max-width:620px){
 .block-container{padding-top:1rem;padding-bottom:115px}
 iframe[title^="axiom.chat_component"]{bottom:10px!important;width:calc(100vw - 20px)!important}
}
</style>''', unsafe_allow_html=True)
store=Store()
mode=os.getenv('RAG_BRIDGE_MODE','all')
read_only=os.getenv('RAG_BRIDGE_READ_ONLY','0') == '1'
pages=['Knowledge Studio','AI Assistant','Voice Intelligence']
all_pages=pages+['Developer Observatory','RAG Assistant']
initial='Knowledge Studio'
if 'workspace' not in st.session_state: st.session_state.workspace=initial
if 'messages' not in st.session_state: st.session_state.messages=[]
if 'active_scope' not in st.session_state: st.session_state.active_scope=[]
if 'voice_open' not in st.session_state: st.session_state.voice_open=False
if 'voice_consent' not in st.session_state: st.session_state.voice_consent=False

def ingestion_worker(files, profile, job):
    started=job['started']
    size,overlap=PROFILES[profile]
    job['status']='running'

    def progress(event):
        elapsed=time.perf_counter()-started
        job['elapsed']=elapsed
        stage=event['stage']
        job['stage']=stage
        if stage in {'extraction','chunking'}:
            done=event['page']
            total=event['total_pages']
            job.update(
                current_document=event.get('document',''),
                completed_pages=done,
                total_pages=total,
                chunks=event['chunks'],
                sample=event.get('sample',''),
            )
            if stage=='extraction':
                job['progress']=0.05+0.25*(done/total)
            else:
                job['progress']=0.30+0.20*(done/total)
            if done>=3:
                job['remaining']=elapsed/done*(total-done)
            else:
                job['remaining']=None
        elif stage=='embedding':
            completed=event['completed']
            total=event['total']
            job.update(
                embedding_completed=completed,
                embedding_total=total,
                progress=0.50+0.45*(completed/total),
            )
            job['remaining']=elapsed/completed*(total-completed) if completed>=8 else None
        elif stage=='indexing':
            job.update(
                embedding_completed=event['completed'],
                embedding_total=event['total'],
                progress=0.95,
            )

    try:
        created=0
        chunks=0
        for file in files:
            job['current_document']=file['name']
            def document_progress(event):
                event['document']=file['name']
                progress(event)
            doc=store.add(
                file['name'],
                file['bytes'],
                size=size,
                overlap=overlap,
                profile=profile,
                on_progress=document_progress,
            )
            created+=1
            chunks+=doc['chunks']
            job.update(completed_documents=created,chunks_created=chunks)
        job['stage']='embedding'
        count,dimensions=store.build_vectors(on_progress=progress)
        job.update(
            status='complete',
            progress=1.0,
            elapsed=time.perf_counter()-started,
            remaining=None,
            vectors=count,
            dimensions=dimensions,
        )
    except Exception as exc:
        job.update(status='error',error=f'{type(exc).__name__}: {exc}')

@st.fragment(run_every=0.1)
def render_ingestion_job():
    job=st.session_state.get('ingestion_job')
    if not job:
        return
    status=job['status']
    if status=='running':
        labels={
            'extraction':'Extracting document text',
            'chunking':'Breaking document into knowledge segments',
            'embedding':'Creating local embeddings',
            'indexing':'Persisting vector index',
        }
        label=labels.get(job.get('stage'),'Preparing documents')
        st.progress(job.get('progress',0.0),text=label)
        if job.get('current_document'):
            st.caption(f"Current document · {job['current_document']}")
        if job.get('stage') in {'extraction','chunking'}:
            st.caption(
                f"{job.get('completed_pages',0)}/{job.get('total_pages',0)} physical pages"
                f" · {job.get('chunks',0)} segments"
            )
        elif job.get('stage')=='embedding':
            st.caption(
                f"{job.get('embedding_completed',0)}/{job.get('embedding_total',0)} embeddings"
            )
        if job.get('sample'):
            st.code(job['sample'],language=None)
        elapsed=job.get('elapsed',0.0)
        remaining=job.get('remaining')
        eta='Calculating remaining time...' if remaining is None else f'Estimated remaining: {remaining:.0f}s'
        st.caption(f'Elapsed: {elapsed:.1f}s · {eta}')
    elif status=='complete':
        if not job.get('cache_cleared'):
            get_retriever.clear()
            job['cache_cleared']=True
        st.success(
            f"Your knowledge is ready. {job['completed_documents']} documents"
            f" · {job['chunks_created']} segments"
            f" · {job['elapsed']:.1f}s"
            f" · {job['vectors']} vectors ({job['dimensions']} dimensions)."
        )
        a,b=st.columns(2)
        if a.button('Ask your documents',type='primary'):
            switch_to('AI Assistant')
            st.rerun()
        if b.button('Start a voice conversation'):
            switch_to('Voice Intelligence')
            st.rerun()
    elif status=='error':
        st.error(f"Ingestion failed: {job['error']}")

def switch_to(name):
    st.session_state.workspace=name
    st.query_params['workspace']=name

requested=st.query_params.get('workspace')
if requested in all_pages: st.session_state.workspace=requested
page=st.session_state.workspace
docs=store.documents()
startup.empty()
st.markdown('',unsafe_allow_html=True)
root=store.root if store.version() else Path('data/index') if Path('data/index/chunks.json').exists() else Path('data/demo_index')

workspace_choice=st.radio(
    'Workspace',
    pages,
    index=pages.index(page) if page in pages else 0,
    horizontal=True,
    label_visibility='collapsed',
)
if page in pages and workspace_choice!=page:
    switch_to(workspace_choice)
    st.rerun()

@st.cache_resource(max_entries=2)
def get_retriever(path,version,use_dense):
    chunks=Store(path).chunks() if Path(path)==store.root else load_chunks(Path(path)/'chunks.json')
    dense=Dense(chunks,np.load(Path(path)/'vectors.npy',allow_pickle=False)) if use_dense else None
    return Retriever(chunks,dense)

def model_ready(): return store.vectors_valid() if root == store.root else (root/'vectors.npy').exists()
def retrieve(question,scope,diagnostics):
    use_dense=model_ready()
    version=store.version() if root==store.root else (root/'chunks.json').stat().st_mtime_ns
    retriever=get_retriever(str(root),version,use_dense)
    return retriever.search(question,'hybrid' if use_dense else 'bm25',5,document_ids=scope,diagnostics=diagnostics)

def perform_query(question):
    query=question.strip()[:2000]
    previous=[m['text'] for m in st.session_state.messages if m['role']=='user']
    retrieval_query=query
    if previous and (query.lower().startswith(('explain that','what about','how is it','how does it','why is it','and '))):
        retrieval_query=previous[-1][:500]+' '+query
    st.session_state.messages.append({'role':'user','text':query})
    started=time.perf_counter()
    scope=st.session_state.active_scope or None
    with st.status('Searching your knowledge…',expanded=True) as status:
        stages={}
        candidates=retrieve(retrieval_query,scope,stages)
        cosine=stages.pop('cosines',{})
        if cosine:
            ranked_at=time.perf_counter()
            query_terms=terms(retrieval_query)
            candidates.sort(key=lambda hit:-len(query_terms & terms(hit[0].text)))
            stages['Local rerank ms']=round((time.perf_counter()-ranked_at)*1000,2)
        corpus=store.chunks() if root==store.root else load_chunks(root/'chunks.json')
        if scope:
            corpus=[c for c in corpus if c.id.split(':',1)[0] in {d[:16] for d in scope}]
        hits=select_evidence(corpus,candidates)
        weak=[]
        retrieval_ms=(time.perf_counter()-started)*1000
        st.write(f'Found {len(hits)} passages.')
        status.update(label='Preparing your answer…',state='running')
        generated=time.perf_counter()
        # The prior user question is supplied only for explicit, short follow-ups.
        response,trace=answer(retrieval_query,hits)
        trace.update({'weak':weak,'stages':stages,'chunks':[c.id for c,_ in hits],
                      'match':[cosine.get(c.id) for c,_ in hits],'retrieval_ms':round(retrieval_ms,1),'generation_ms':round((time.perf_counter()-generated)*1000,1), 'strategy':'hybrid' if model_ready() else 'BM25','passages':len(hits)})
        status.update(label='Search complete',state='complete')
    st.session_state.messages.append({'role':'assistant','text':response,'evidence':[(c.source,c.page,c.text,float(score)) for c,score in hits], 'trace':trace, 'question':retrieval_query})
    st.session_state.messages=st.session_state.messages[-20:]
    st.session_state.last_trace=trace

def render_message(message, message_key):
    with st.chat_message(message['role']):
        trace=message.get('trace')
        if trace and trace['fallback'] and message.get('evidence'):
            st.markdown('#### Matching passages')
        else:
            st.write(message['text'])
        if trace and not message.get('evidence'):
            st.caption('Not Found · no passage met the evidence filter.')
        if trace and not trace['fallback']:
            st.caption(f"{trace['actual_provider']} · {trace['actual_model']}")
        if trace and trace.get('weak'):
            with st.expander('Weak matches · excluded from the answer'):
                for source,pg,similarity in trace['weak']:
                    match=f' · match score {max(0,min(100,round(similarity*100)))}%' if similarity is not None else ''
                    st.caption(f'{source} · physical page {pg}{match}')
        if message.get('evidence'):
            if trace and trace['fallback'] and (trace['attempts'] or page=='Voice Intelligence'):
                st.info(fallback_reason(trace))
            for i,(source,pg,text,score) in enumerate(message['evidence'],1):
                st.markdown(f'**[S{i}] {source} · physical page {pg}**')
                matches=trace.get('match',[])
                if len(matches)>=i and matches[i-1] is not None:
                    score_pct=min(100,max(0,round(matches[i-1]*100)))
                    label='Strong' if matches[i-1]>=0.741 else 'Partial'
                    if score_pct>=50:
                        st.progress(score_pct,text=f'{label} · match score {score_pct}%')
                for sentence in excerpts(message.get('question',''),text):
                    query_terms=terms(message.get('question',''))
                    words=re.split(r'(\w+(?:-\w+)*)',sentence)
                    highlighted=''.join(f'<strong>{html.escape(w)}</strong>' if w.casefold() in query_terms else html.escape(w) for w in words)
                    st.markdown(f'<p>{highlighted}</p>',unsafe_allow_html=True)
                with st.expander('Show full chunk'):
                    st.text(text)
            for left,left_text,right,right_text in numeric_disagreements(message.get('question',''),message['evidence']):
                st.markdown('**Sources give different numbers**')
                a,b=st.columns(2)
                a.caption(f'[S{left}]')
                a.text(left_text)
                b.caption(f'[S{right}]')
                b.text(right_text)
            if len({row[0] for row in message['evidence']})>1:
                with st.expander("Compare source wording"):
                    cols=st.columns(len(message['evidence']))
                    for i,(source,pg,text,_) in enumerate(message['evidence']):
                        cols[i].caption(f'[S{i+1}] {source} · page {pg}')
                        cols[i].text(' '.join(excerpts(message.get('question',''),text)))
            with st.expander('Retrieval journey'):
                timings=trace.get('stages',{})
                steps=[('Question',None),*timings.items(),('Final chunks',None),('Answer ms',trace['generation_ms'])]
                for n,(label,duration) in enumerate(steps):
                    detail=f' · {duration:.2f} ms' if duration is not None else ''
                    st.markdown(f'<div class="bridge-step" style="animation-delay:{n*55}ms">{html.escape(label.removesuffix(" ms"))}{detail}</div>',unsafe_allow_html=True)
                st.button('Inspect embedding map',key=f'map-{message_key}',on_click=switch_to,args=('Developer Observatory',))
                st.caption(f"Selected {len(message['evidence'])} chunks · answer {trace['generation_ms']:.1f} ms")
            st.feedback("thumbs",key=f"rating-{message_key}-{message.get('question','')}")
            export=message['text']+'\n\nSources\n'+'\n\n'.join(f'[S{i}] {source} — physical page {pg}\n{text}' for i,(source,pg,text,_) in enumerate(message['evidence'],1))
            st.download_button('Download answer and sources',export,file_name='rag-bridge-answer.txt',mime='text/plain',key=f'export-{message_key}')

def render_minimal_message(message):
    with st.chat_message(message['role']):
        st.write(message['text'])
        if message['role']=='assistant' and message.get('evidence'):
            for source,page,text,_ in message['evidence']:
                with st.popover(f'{source} · p{page}'):
                    st.text(text)

def scope_selector():
    docs=store.documents() if root==store.root else []
    if not docs: return
    mapping={d['name']:d['id'] for d in docs}
    choice=st.selectbox('Search documents', ['All documents',*mapping],
                        key='document_scope')
    st.session_state.active_scope=[] if choice=='All documents' else [mapping[choice]]

def handle_composer_action(action):
    if not action:
        return
    event_id=action.get('id')
    if event_id and event_id==st.session_state.get('last_composer_event'):
        return
    if event_id:
        st.session_state.last_composer_event=event_id
    name=action.get('action')
    if name=='send':
        perform_query(action.get('text','').strip())
        st.rerun()
    if name=='profile':
        profile=action.get('profile')
        if profile in {'Medium','High'}:
            st.session_state.processing_profile=profile
            st.rerun()
    if name=='voice':
        if not cloud_authorized():
            st.error('Cloud voice is disabled by the authorization setting.')
            return
        st.session_state.voice_open=True
        st.rerun()
    if name=='upload':
        if read_only:
            st.error('This workspace is read-only.')
            return
        try:
            profile=st.session_state.get('processing_profile','Medium')
            size,overlap=PROFILES[profile]
            for file in action.get('files',[]):
                store.add(file['name'],base64.b64decode(file['data']),size=size,overlap=overlap,profile=profile)
            get_retriever.clear()
            with st.spinner('Building the local search index…'):
                store.build_vectors()
            get_retriever.clear()
            st.rerun()
        except ValueError as exc:
            st.error(str(exc))
        except Exception as exc:
            st.error(f'Upload failed ({type(exc).__name__}).')
    if name=='upload_error':
        st.error(action.get('message','The files could not be read.'))
    if name=='remove':
        if read_only:
            st.error('This workspace is read-only.')
            return
        try:
            store.remove(action['id'])
            get_retriever.clear()
            st.rerun()
        except (ValueError,KeyError) as exc:
            st.error(str(exc))

def handle_voice_action(action):
    if not action:
        return
    event_id=action.get('id')
    if event_id and event_id==st.session_state.get('last_voice_event'):
        return
    if event_id:
        st.session_state.last_voice_event=event_id
    name=action.get('action')
    if name=='consent':
        st.session_state.voice_consent=True
        st.rerun()
    if name=='cancel':
        st.session_state.voice_open=False
        st.rerun()
    if name=='end':
        for entry in action.get('transcript',[]):
            st.session_state.messages.append({
                'role':'assistant' if entry.get('role')=='assistant' else 'user',
                'text':entry.get('text',''),
            })
        st.session_state.voice_open=False
        st.rerun()

if page=='Knowledge Studio':
    st.markdown(
        '<div class="bridge-kicker">RAG BRIDGE · VOICE ASSISTANT</div>'
        '<div class="bridge-title">Intelligence begins with your documents.</div>'
        '<div class="bridge-subtitle">Upload your organization&apos;s documents and turn them into searchable, conversational knowledge.</div>',
        unsafe_allow_html=True,
    )
    st.markdown('<div id="library"></div>',unsafe_allow_html=True)
    st.subheader('Your documents')
    st.write("Add documents to your shared library, then ask questions below.")
    if read_only: st.info('This workspace is read-only.')
    else:
        uploads=st.file_uploader(
            'Drop your documents here',
            type=['pdf','txt','md'],
            accept_multiple_files=True,
            key='knowledge_uploads',
            help='PDF, TXT and Markdown · 25 MiB maximum per file.',
        )
        profile=st.radio(
            'Processing intensity',
            options=list(PROFILES),
            index=list(PROFILES).index(st.session_state.get('processing_profile','Medium')),
            horizontal=True,
            key='processing_profile',
            help='Higher intensity uses smaller segments and can take longer. Accuracy is not guaranteed.',
        )
        st.caption('Profiles apply to newly uploaded documents. Existing indexes are not silently changed.')
        active_job=st.session_state.get('ingestion_job')
        job_running=bool(active_job and active_job.get('status')=='running')
        if st.button(
            'Retry ingestion' if active_job and active_job.get('status')=='error' else 'Prepare knowledge',
            type='primary',
            disabled=not uploads or job_running,
        ):
            payload=[{'name':file.name,'bytes':file.getvalue(),'file_id':file.file_id} for file in uploads]
            job={
                'status':'running',
                'started':time.perf_counter(),
                'elapsed':0.0,
                'progress':0.0,
                'stage':'preparing',
                'completed_documents':0,
                'chunks_created':0,
                'remaining':None,
            }
            st.session_state.ingestion_job=job
            thread=threading.Thread(
                target=ingestion_worker,
                args=(payload,profile,job),
                daemon=True,
            )
            thread.start()
            st.rerun()
        render_ingestion_job()
        st.caption('Scanned pages, tables and diagrams may not be extracted correctly. Progress counts reflect actual extraction and embedding events.')
    st.divider(); st.subheader('Knowledge library')
    docs=store.documents()
    if not docs: st.info('Your knowledge base is empty. Upload a document to get started.')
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

    if page=='RAG Assistant':
        st.markdown('<div id="conversation"></div>',unsafe_allow_html=True)
        st.header('Ask your documents')
        scope_selector()
        if not st.session_state.messages:
            if docs:
                st.info(f"Hello. I can answer from your {len(docs)} indexed document(s), show their sources and listen for a local voice question.")
            else:
                st.info("Hello. Add a document above, then ask a question or use the local voice companion below.")
        if not enabled('ALLOW_EXTERNAL_INFERENCE') or not any(enabled('ALLOW_'+provider) and os.getenv(provider+'_API_KEY') for provider in ('GROQ','OPENROUTER')):
            st.info(fallback_reason({'attempts':[]}))
        for i,message in enumerate(st.session_state.messages):
            render_message(message,i)
        question=st.chat_input('Ask a question about your documents',max_chars=2000)
        if question:
            try:
                perform_query(question)
                st.rerun()
            except Exception as exc:
                st.error(f'Search failed ({type(exc).__name__}).')
        clear_col,end_col=st.columns(2)
        if clear_col.button('Clear conversation'):
            st.session_state.messages=[]
            st.rerun()
        if end_col.button('End session'):
            st.session_state.messages=[]
            st.session_state.transcript=''
            st.session_state.microphone_listening=False
            st.session_state.voice_mode='Live voice assistant'
            st.info('Session ended. Your indexed document library is ready for another session.')
        st.markdown('<div id="voice"></div>',unsafe_allow_html=True)
        st.header('Voice companion')
        voice_mode=st.selectbox('Voice mode',
            ['Live voice assistant','Push to talk','Upload audio file'],
            key='voice_mode',index=0)
        microphone_active=False
        sound=None
        if voice_mode=='Live voice assistant':
            if 'microphone_listening' not in st.session_state:
                st.session_state.microphone_listening=False
            if st.button('🎙  Stop listening' if st.session_state.microphone_listening else '🎙  Start listening',
                         type='primary',use_container_width=True):
                st.session_state.microphone_listening=not st.session_state.microphone_listening
            from axiom.live_voice import live_microphone
            microphone_active=live_microphone(st.session_state.microphone_listening)
        elif voice_mode=='Push to talk':
            sound=st.audio_input('Hold to record a question')
        else:
            sound=st.file_uploader('Choose an audio file',type=['wav','mp3','m4a','ogg','webm'])
        if sound and voice_mode!='Live voice assistant':
            st.audio(sound)
            if st.button('Transcribe audio',key='transcribe-selected-audio'):
                if not enabled('ALLOW_GROQ_AUDIO'):
                    st.info('Audio file transcription requires ALLOW_GROQ_AUDIO authorization in .env.')
                elif not os.getenv('GROQ_API_KEY'):
                    st.info('Configure the Groq key after authorizing external audio processing.')
                else:
                    try:
                        st.session_state.transcript=transcribe_audio(
                            sound.getvalue(),getattr(sound,'name','recording.wav'),
                            getattr(sound,'type','audio/wav'),os.environ['GROQ_API_KEY'])
                    except Exception as exc:
                        st.error(f'Transcription failed ({type(exc).__name__}).')
        if 'pending_transcript' in st.session_state:
            st.session_state.transcript=st.session_state.pop('pending_transcript')
        transcript=st.text_area('Transcript · editable',key='transcript',max_chars=2000)
        send_voice=st.button('Send',disabled=not transcript.strip())
        if st.session_state.pop('pending_voice_send',False):
            st.session_state.transcript=transcript
            perform_query(transcript)
            st.rerun()
        if send_voice:
            perform_query(transcript)
            st.rerun()
        if st.session_state.messages:
            last=next((m for m in reversed(st.session_state.messages) if m['role']=='assistant'),None)
            if last and not microphone_active:
                matches=last['trace'].get('match',[])
                available_matches=[value for value in matches if value is not None]
                score=round(max(available_matches)*100) if available_matches else None
                from axiom.voice import speech_for_answer
                supported=bool(last['evidence']) and not last['trace']['fallback'] and '[S' in last['text'] and last['text']!=REFUSAL
                spoken=speech_for_answer(last['text'],score,supported)
                if spoken:
                    components.html(speech_controls(spoken),height=145)
                elif score is not None and score<50:
                    st.caption('This is not clearly mentioned in your documents.')

elif page=='RAG Assistant':
    if 'processing_profile' not in st.session_state:
        st.session_state.processing_profile='Medium'
    _,settings=st.columns([20,1])
    with settings.popover('⚙',help='Settings'):
        if st.button('Developer tools'):
            switch_to('Developer Observatory')
            st.rerun()
        if st.button('Reader'):
            st.query_params['reading']=READER_FILES[0]
            switch_to('Developer Observatory')
            st.rerun()
    for i,message in enumerate(st.session_state.messages):
        render_minimal_message(message)
    action=chat_composer(
        documents=[{'id':d['id'],'name':d['name']} for d in store.documents()],
        hints=dictation_hints(store.documents(),store.chunks()),
        profile=st.session_state.processing_profile,
        read_only=read_only,
        key='chat_composer',
    )
    handle_composer_action(action)
    if st.session_state.voice_open:
        voice_action=voice_component(
            consent_accepted=st.session_state.voice_consent,
            hints=dictation_hints(store.documents(),store.chunks()),
            key='voice_view',
        )
        handle_voice_action(voice_action)

elif page=='AI Assistant':
    st.markdown('<div class="bridge-kicker">02 / AI ASSISTANT</div>',unsafe_allow_html=True)
    st.header('What would you like to understand?')
    scope_selector()
    if not enabled('ALLOW_EXTERNAL_INFERENCE') or not any(
        enabled('ALLOW_'+provider) and os.getenv(provider+'_API_KEY') for provider in ('GROQ','OPENROUTER')
    ):
        st.info(fallback_reason({'attempts':[]}))
    if not st.session_state.messages:
        st.caption('Ask about the documents in your knowledge library. Answers and sources appear here.')
    for i,message in enumerate(st.session_state.messages): render_message(message,i)
    question=st.chat_input('Ask anything about your knowledge base...',max_chars=2000)
    if question:
        try: perform_query(question); st.rerun()
        except Exception as exc: st.error(f'Search failed ({type(exc).__name__}). Check the local index in Developer Observatory.')
    a,b=st.columns(2)
    if a.button('New conversation'): st.session_state.messages=[]; st.rerun()
    b.button('◉  Voice conversation',on_click=switch_to,args=('Voice Intelligence',))

elif page=='Developer Observatory':
    pass
else:
    st.markdown('<div class="bridge-kicker">03 / VOICE INTELLIGENCE</div>',unsafe_allow_html=True)
    st.header('A conversation with your knowledge.')
    scope_selector()
    microphone_active=False
    if st.toggle('Use live local microphone'):
        from axiom.live_voice import live_microphone
        microphone_active=live_microphone()
    st.caption('Recorded-file transcription sends audio to Groq when authorized. Live microphone transcription uses local CPU inference.')
    if 'pending_transcript' in st.session_state:
        st.session_state.transcript=st.session_state.pop('pending_transcript')
    sound=st.audio_input('Record a question')
    upload=st.file_uploader('Or choose a recording',type=['wav','mp3','m4a','ogg','webm'])
    sound=sound or upload
    if sound: st.audio(sound)
    if st.button('Transcribe recording'):
        if not enabled('ALLOW_GROQ_AUDIO'): st.info('Enable ALLOW_GROQ_AUDIO in .env after reviewing Groq data handling.')
        elif not sound or not os.getenv('GROQ_API_KEY'): st.info('Provide a recording and configure a Groq key.')
        else:
            try:
                t=time.perf_counter(); st.session_state.transcript=transcribe_audio(sound.getvalue(),sound.name,sound.type,os.environ['GROQ_API_KEY'])
                st.session_state.voice_ms=round((time.perf_counter()-t)*1000,1)
            except (requests.RequestException,ValueError,KeyError) as exc: st.error(f'Transcription failed ({type(exc).__name__}).')
    with st.form('review_voice_question',border=False):
        transcript=st.text_area('Transcript · editable',key='transcript',max_chars=2000)
        confirmed=True
        if st.session_state.get('confirm_speech'):
            confirmed=st.checkbox('I reviewed and corrected the unclear transcript.')
        submit_voice=st.form_submit_button('Ask your knowledge',type='primary')
    if submit_voice:
        if not transcript.strip():
            st.info('Enter or record a question first.')
        elif not confirmed:
            st.info('Review the unclear transcript and confirm it before submitting.')
        else:
            try:
                perform_query(transcript)
                st.session_state.confirm_speech=False
                st.rerun()
            except Exception as exc:
                st.error(f'Search failed ({type(exc).__name__}).')
    if st.session_state.messages:
        last=next((m for m in reversed(st.session_state.messages) if m['role']=='assistant'),None)
        if last:
            render_message(last,'voice')
            spoken=last['text']
            if last['trace']['fallback'] and last.get('evidence'):
                spoken=' '.join(sentence for _,_,text,_ in last['evidence']
                                for sentence in excerpts(last.get('question',''),text))
            if not microphone_active:
                components.html(speech_controls(spoken),height=145)
            st.caption('Playback requires an installed local English voice.')

if page=='Developer Observatory':
    st.markdown('<div class="bridge-kicker">DEVELOPER OBSERVATORY</div>',unsafe_allow_html=True)
    st.header('Technical observability')
    st.caption('Local prototype · no authentication or tenant isolation · source IDs do not prove factual support')
    a,b,c=st.columns(3)
    a.metric('Documents',len(store.documents())); b.metric('Segments',len(store.chunks())); c.metric('Peak process RSS',f'{resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024:.0f} MiB')
    st.write({'embedding':'BAAI/bge-small-en-v1.5','dimensions':384,'semantic_index':'present' if model_ready() else 'not built','external_inference':'authorized' if enabled('ALLOW_EXTERNAL_INFERENCE') else 'disabled','groq_key':'configured' if os.getenv('GROQ_API_KEY') else 'not configured','openrouter_key':'configured' if os.getenv('OPENROUTER_API_KEY') else 'not configured'})
    if st.session_state.get('last_trace'): st.json(st.session_state.last_trace)
    with st.expander('Compare retrieval modes'):
        comparison_query=st.text_input('Question for retrieval comparison',max_chars=500)
        if st.button('Compare rankings',disabled=not comparison_query.strip()):
            try:
                use_dense=model_ready()
                version=store.version() if root==store.root else (root/'chunks.json').stat().st_mtime_ns
                engine=get_retriever(str(root),version,use_dense)
                modes=['bm25']+(['dense','hybrid'] if use_dense else [])
                columns=st.columns(len(modes))
                for column,retrieval_mode in zip(columns,modes):
                    start=time.perf_counter()
                    hits=engine.search(comparison_query,retrieval_mode,k=5,document_ids=st.session_state.active_scope or None)
                    column.markdown(f'**{retrieval_mode.upper()}** · {(time.perf_counter()-start)*1000:.1f} ms')
                    for rank,(chunk,score) in enumerate(hits,1):
                        column.caption(f'{rank}. {chunk.source} · page {chunk.page} · score {score:.4f}')
                if not use_dense: st.info('Build the semantic index to compare dense and hybrid modes.')
                st.caption('Raw scores are ranking signals, not percentages or accuracy.')
            except Exception as exc: st.error(f'Comparison failed ({type(exc).__name__}).')
    with st.expander('Embedding map'):
        if st.button('Project current vectors',disabled=not store.vectors_valid()):
            import pandas as pd
            chunks=store.chunks()
            vectors=np.load(store.root/'vectors.npy',allow_pickle=False)
            if len(chunks)==len(vectors) and len(chunks)>=2:
                centered=vectors-vectors.mean(axis=0)
                _,_,axes=np.linalg.svd(centered,full_matrices=False)
                points=centered@axes[:2].T
                used=set(st.session_state.get('last_trace',{}).get('chunks',[]))
                frame=pd.DataFrame(points,columns=['PC1','PC2'])
                frame['Source']=['Last answer' if c.id in used else 'Corpus' for c in chunks]
                st.scatter_chart(frame,x='PC1',y='PC2',color='Source')
            else: st.info('Two aligned chunk vectors are required.')
    with st.expander('Chunk explorer'):
        chunks=store.chunks()
        if chunks:
            available_sources=sorted({c.source for c in chunks})
            source=st.selectbox('Document',available_sources)
            selected=[c for c in chunks if c.source==source]
            lengths=[len(c.text.split()) for c in selected]
            metadata=next((d for d in store.documents() if d['name']==source),{})
            st.caption(f"{len(selected)} chunks · {len({c.page for c in selected})} pages with chunks · mean {sum(lengths)/len(lengths):.1f} words · configured overlap {metadata.get('overlap','unknown')} words")
            import pandas as pd
            histogram=chunk_length_histogram(selected)
            st.bar_chart(pd.DataFrame({'chunk length (words)':list(histogram), 'chunks':list(histogram.values())}).set_index('chunk length (words)'))
            index=st.number_input('Chunk',min_value=1,max_value=len(selected),value=1,step=1)-1
            chunk=selected[index]
            st.caption(f'{chunk.source} · physical page {chunk.page} · ID {chunk.id} · {len(chunk.text.split())} words')
            first_on_page=next(c for c in selected if c.page==chunk.page)
            heading=re.match(r'^\d+\s+(\d+(?:\.\d+)+\s+.{1,100}?)\s+NASA SYSTEMS ENGINEERING HANDBOOK',first_on_page.text)
            st.caption('Page section · '+(heading.group(1) if heading else 'No recognized section header'))
            previous=selected[index-1] if index and selected[index-1].page==chunk.page else None
            overlap,rest=shared_boundary(previous.text,chunk.text) if previous else ('',chunk.text)
            if overlap:
                st.caption(f'Shared boundary with previous chunk · {len(overlap.split())} words')
                st.code(overlap,language=None)
            st.text(rest)
        else: st.info('Index a document to inspect chunks.')
    linked=st.query_params.get('reading')
    with st.expander('Reading Studio',expanded=linked in READER_FILES):
        st.caption('Select an allowlisted learning document. For clickable relative links, open reader/ in VS Code.')
        if linked in READER_FILES and linked!=st.session_state.get('last_reader_link'):
            st.session_state.reader_index=READER_FILES.index(linked)
            st.session_state.last_reader_link=linked
        if 'reader_index' not in st.session_state: st.session_state.reader_index=0
        def select_reader(offset):
            st.session_state.reader_index=max(0,min(len(READER_FILES)-1,st.session_state.reader_index+offset))
        st.selectbox('Reading document', range(len(READER_FILES)), format_func=lambda i: READER_FILES[i], key='reader_index')
        a,b=st.columns(2)
        a.button('Previous',on_click=select_reader,args=(-1,),disabled=st.session_state.reader_index==0)
        b.button('Next',on_click=select_reader,args=(1,),disabled=st.session_state.reader_index==len(READER_FILES)-1)
        content=read_document(READER_FILES[st.session_state.reader_index])
        for filename in READER_FILES:
            content=content.replace(']('+filename+')','](?workspace=Developer%20Observatory&reading='+filename+')')
        st.markdown(content)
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
