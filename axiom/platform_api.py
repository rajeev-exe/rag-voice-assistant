"""Single-user, loopback React application."""
import asyncio
import base64
import hashlib
import json
import os
import resource
import re
from queue import Queue, Empty
from threading import Thread
from contextlib import asynccontextmanager, suppress
from datetime import datetime, timezone
from uuid import uuid4

import websockets
from fastapi import Body, FastAPI, File, Form, HTTPException, UploadFile, WebSocket, Depends, Request, Response
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.websockets import WebSocketDisconnect

from .config import PROFILES, enabled, load_env
from .reader import FILES, read_document
from .dictation import cloud_setup, parse_cloud_message
from .voice import transcribe_audio, MAX_AUDIO_BYTES
from .store import MAX_BYTES

from .workspaces import Workspaces, Workspace, workspace
from typing import Annotated, Literal
from time import perf_counter

Owned = Annotated[Workspace, Depends(workspace)]
load_env()


@asynccontextmanager
async def lifespan(app):
    app.state.workspaces = Workspaces()
    # Load the already-cached CPU model before the first upload when possible.
    # The request path uses the same lock and singleton if it arrives first.
    def warm_embedding():
        from .session_search import MODEL_LOCK, encoder
        with MODEL_LOCK:
            encoder()
    Thread(target=warm_embedding, daemon=True, name="rag-bge-warmup").start()
    try:
        yield
    finally:
        app.state.workspaces.close()


app = FastAPI(lifespan=lifespan)


@app.post("/api/comparison/{case_id}/{position}")
def compare(case_id: str, position: str, w: Owned):
    from eval.comparison import comparison
    if position not in {"beginning","middle","end"}:
        raise HTTPException(422,"Unknown placement")
    if not enabled("GENERATION_FREE_VERIFIED"):
        raise HTTPException(403,"Free generation is disabled")
    try:
        return comparison(case_id,position)
    except ValueError as exc:
        raise HTTPException(422,str(exc)) from None


@app.get("/api/evaluation")
def evaluation():
    from eval.lab import ROOT
    path = ROOT / "results.json"
    if not path.exists():
        raise HTTPException(404,"Synthetic benchmark has not been run")
    return {name:{k:v for k,v in run.items() if k!="rows"} for name,run in json.loads(path.read_text()).items()}


@app.get("/api/reader")
def chapters():
    return FILES


@app.get("/api/reader/{chapter}")
def chapter_text(chapter: str):
    if chapter not in FILES:
        raise HTTPException(404)
    return read_document(chapter)


app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])


@app.middleware("http")
async def origin_check(request, call_next):
    runtime_id=request.headers.get("x-rag-runtime")
    if runtime_id and runtime_id != request.app.state.workspaces.runtime.path.name:
        return JSONResponse({"detail":"Session restarted"},status_code=409)
    if request.method not in {"GET", "HEAD"} and request.headers.get("origin") not in {
        None, str(request.base_url).rstrip("/")
    }:
        return JSONResponse({"detail": "Origin mismatch"}, status_code=403)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/api/diagnostics")
def diagnostics(w: Owned):
    search = w.search
    return {"backendPeakMiB":round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,1),
            "cacheHits":search.cache_hits, "cacheMisses":search.cache_misses,
            "retrieval":"Hybrid" if search.index.dense else "BM25", "warning":search.warning}


def live_ready():
    if os.getenv("GEMINI_STT_MODEL", "gemini-transcribe-live-1") != "gemini-transcribe-live-1":
        return False
    if os.getenv("ENABLE_LIVE_TRANSCRIPTION", "true").lower() not in {"true", "yes", "1"}:
        return False
    return all(enabled(flag) for flag in ("ALLOW_EXTERNAL_INFERENCE", "ALLOW_GEMINI_AUDIO",
               "ALLOW_GEMINI", "GEMINI_TRANSCRIBE_FREE_VERIFIED")) and bool(os.getenv("GEMINI_API_KEY"))


@app.get("/api/health")
def health(request: Request, response: Response):
    token, w = request.app.state.workspaces.open(request.cookies.get("rag_session"))
    if token != request.cookies.get("rag_session"):
        response.set_cookie("rag_session", token, httponly=True, samesite="strict", path="/api")

    return {"recorded":recorded_ready(),"application":"rag-bridge-session", "runtime":w.runtime, "readOnly": enabled("RAG_BRIDGE_READ_ONLY"), "localSpeech":enabled("RAG_LOCAL_SPEECH"), "liveConfigured": live_ready() or enabled("RAG_LOCAL_SPEECH"), "profiles": list(PROFILES)}


def recorded_ready():
    return all(enabled(flag) for flag in ("ALLOW_EXTERNAL_INFERENCE","ALLOW_GROQ_AUDIO","GENERATION_FREE_VERIFIED")) and bool(os.getenv("GROQ_API_KEY"))


@app.post("/api/voice/recording")
def transcribe_recording(w: Owned, file: UploadFile = File()):
    if not recorded_ready():
        raise HTTPException(403,"Recorded transcription is disabled")
    try:
        return {"text":transcribe_audio(file.file.read(MAX_AUDIO_BYTES+1),"recording",file.content_type,os.environ["GROQ_API_KEY"])}
    except ValueError:
        raise HTTPException(422,"Recording is empty, too large or could not be transcribed") from None
    except Exception:
        raise HTTPException(502,"Recorded transcription service unavailable") from None


@app.get("/api/documents")
def documents(w: Owned):
    store = w.store
    return store.documents()


@app.delete("/api/documents/{digest}")
def remove_document(digest: str, w: Owned):
    store, search = w.store, w.search
    if enabled("RAG_BRIDGE_READ_ONLY"):
        raise HTTPException(403, "Document library is read-only")
    try:
        with search.lock:
            store.remove(digest)
            search.refresh()
    except ValueError:
        raise HTTPException(404, "Document unavailable") from None


@app.post("/api/documents")
def upload(w: Owned, file: UploadFile = File(), profile: str = Form()):
    store, search = w.store, w.search
    if enabled("RAG_BRIDGE_READ_ONLY"):
        raise HTTPException(403, "Document library is read-only")
    if profile not in PROFILES:
        raise HTTPException(422, "Unknown profile")
    size, overlap = PROFILES[profile]
    try:
        with search.lock:
            return store.add(file.filename, file.file.read(MAX_BYTES + 1), size=size, overlap=overlap, profile=profile, prepare=search.prepare)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None


@app.get("/api/documents/{document_id}/events")
def document_events(document_id: str, w: Owned):
    event_dir = w.store.root / "pipeline-events"
    matches = sorted(event_dir.glob(f"{document_id[:16]}*.jsonl")) if event_dir.exists() else []
    if not matches:
        raise HTTPException(404, "Pipeline event log not found")
    events = [json.loads(line) for line in matches[-1].read_text(encoding="utf-8").splitlines() if line.strip()]
    return {"document_id": document_id, "events": events}


@app.post("/api/documents/stream")
def upload_stream(request: Request, w: Owned, file: UploadFile = File(), profile: str = Form()):
    store, search = w.store, w.search
    if enabled("RAG_BRIDGE_READ_ONLY"):
        raise HTTPException(403, "Document library is read-only")
    if profile not in PROFILES:
        raise HTTPException(422, "Unknown profile")
    data = file.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "Document exceeds 25 MiB")
    name = file.filename
    updates = Queue()

    started = perf_counter()
    document_id = hashlib.sha256(data).hexdigest()[:16]
    event_dir = w.store.root / "pipeline-events"
    event_dir.mkdir(parents=True, exist_ok=True)
    event_log = event_dir / f"{document_id}.jsonl"

    def emit(event):
        event = dict(event)
        event.update(timestamp=datetime.now(timezone.utc).isoformat(), document_id=document_id)
        event.update(elapsed_ms=round((perf_counter()-started)*1000,1), name=name, profile=profile)
        with event_log.open("a", encoding="utf-8") as log:
            log.write(json.dumps(event, ensure_ascii=False) + "\n")
        updates.put(event)

    def ingest_file():
        try:
            event_log.unlink(missing_ok=True)
            emit({"stage":"uploaded"})
            emit({"stage":"validating"})
            size, overlap = PROFILES[profile]
            with search.lock:
                doc = store.add(name, data, size=size, overlap=overlap, profile=profile, on_progress=emit, prepare=search.prepare)
                search.refresh(emit)
                if search.warning:
                    emit({"stage":"warning","message":search.warning})
            emit({"stage":"indexing_bm25"})
            emit({"stage":"indexing_dense"})
            emit({"stage":"ready","document":doc,"embedding_available":bool(search.index.dense),"vectors":sum(c.metadata.get("document_id")==doc["document_id"] for c in search.index.chunks if c.id in search.vectors)})
        except ValueError as exc:
            emit({"stage":"error","message":str(exc)})
        except Exception:
            emit({"stage":"error","message":"Document processing failed."})

    def stream():
        chunk_index = 0
        Thread(target=ingest_file, daemon=True).start()
        while True:
            event = updates.get()
            if "text/event-stream" in request.headers.get("accept", ""):
                mapped = ingest_sse_event(event, chunk_index)
                if event["stage"] == "chunk_created":
                    chunk_index += 1
                if mapped:
                    yield "data: " + json.dumps(mapped) + "\n\n"
            else:
                yield json.dumps(event) + "\n"
            if event["stage"] in {"ready", "error"}:
                break
    return StreamingResponse(stream(), media_type="text/event-stream" if "text/event-stream" in request.headers.get("accept", "") else "application/x-ndjson")


def ingest_sse_event(event, index):
    stage = event["stage"]
    if stage == "extraction":
        return dict(type="extract_page", page=event["page"], pages_total=event["total_pages"])
    if stage == "chunk_created":
        c = event["chunk"]
        return dict(type="chunk_created", index=index, page=c["page"], token_count=c["token_count"],
                    overlap_prev_chars=c["overlap_with_previous"], text_preview=c["text"][:500])
    if stage == "embedding":
        return dict(type="embedding_batch", done=event.get("chunks", event.get("completed", 0)), total=event["total"])
    if stage == "indexed":
        return dict(type="index_progress", done=event["chunks"], total=event["chunks"])
    if stage == "ready":
        return dict(type="ingest_ready", total_ms=event["elapsed_ms"], document_id=event["document"]["document_id"],embedding_available=event.get("embedding_available",False),vectors=event.get("vectors",0))
    if stage == "error":
        return dict(type="ingest_error", message_safe=event["message"])
    return None


@app.get("/api/conversations")
def conversations(w: Owned, search: str = ""):
    with w.history() as con:
        return [dict(row) for row in con.execute("""SELECT * FROM chats WHERE instr(lower(title),lower(?)) OR EXISTS
            (SELECT 1 FROM messages WHERE chat=chats.id AND instr(lower(text),lower(?))) ORDER BY pinned DESC,updated DESC""",
            (search[:200],search[:200]))]


@app.get("/api/conversations/{cid}")
def messages(cid: str, w: Owned):
    with w.history() as con:
        rows = con.execute("SELECT m.*, v.value AS feedback FROM messages m LEFT JOIN votes v ON v.message=m.id WHERE chat=? ORDER BY m.rowid", (cid,))
        if not con.execute("SELECT 1 FROM chats WHERE id=?", (cid,)).fetchone():
            raise HTTPException(404, "Conversation unavailable")
        available = {doc['id'][:16] for doc in w.store.documents()}
        result=[]
        for row in rows:
            trace=json.loads(row["trace"]) if row["trace"] else None
            sources=json.loads(row["sources"])
            for source in sources:
                source["available"]=source["id"].split(":")[0] in available
                if not source["available"]:
                    source["passage"]=""
            result.append({**row,"sources":sources,"trace":trace,
                "contract":answer_contract(row["text"],sources,trace) if trace else None})
        return result


@app.put("/api/messages/{mid}/feedback")
def feedback(mid: str, w: Owned, value: int = Body(ge=-1,le=1)):
    with w.history() as con:
        if not con.execute("SELECT 1 FROM messages WHERE id=?", (mid,)).fetchone():
            raise HTTPException(404)
        con.execute("INSERT OR REPLACE INTO votes VALUES(?,?)", (mid,value))


@app.put("/api/conversations/{cid}/scope")
def set_scope(cid: str, w: Owned, document: str = Body(max_length=64)):
    with w.history() as con:
        con.execute("INSERT OR REPLACE INTO scopes VALUES(?,?)", (cid,document))


@app.get("/api/conversations/{cid}/scope")
def scope(cid: str, w: Owned):
    with w.history() as con:
        row=con.execute("SELECT document FROM scopes WHERE chat=?", (cid,)).fetchone()
        return row[0] if row else ""


class ChatChanges(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=120)
    pinned: bool | None = None


@app.patch("/api/conversations/{cid}")
def edit_chat(cid: str, changes: ChatChanges, w: Owned):
    with w.history() as con:
        con.execute("UPDATE chats SET title=coalesce(?,title),pinned=coalesce(?,pinned) WHERE id=?",
                    (changes.title, changes.pinned, cid))


@app.delete("/api/conversations/{cid}")
def delete(cid: str, w: Owned):
    with w.history() as con:
        if not con.execute("DELETE FROM chats WHERE id=?", (cid,)).rowcount:
            raise HTTPException(404, "Conversation unavailable")
        con.execute("DELETE FROM scopes WHERE chat=?", (cid,))


class AnswerContract(BaseModel):
    status: Literal["answered","partial","clarification","refused","error"]
    answer: str = Field(min_length=1)
    citations: list[str]
    evidence_sufficiency: Literal["sufficient","partial","insufficient"]
    support_validation: Literal["passed","failed","not_evaluated"]
    provider: str
    model: str
    route: str


def answer_contract(answer, sources, trace):
    return AnswerContract.model_validate({**{k:trace[k] for k in ("status","evidence_sufficiency","support_validation","provider","model","route")},
            "answer":answer,"citations":[s["id"] for i,s in enumerate(sources,1) if f"[S{i}]" in answer]}).model_dump()


class Labels(BaseModel):
    expected: str = Field(default="", max_length=2000)
    relevant: list[str] = Field(default_factory=list, max_length=50)
    source_problem: str = Field(default="", max_length=500)


@app.post("/api/messages/{mid}/diagnose")
def diagnosis(mid: str, labels: Labels, w: Owned):
    from .failures import diagnose
    with w.history() as con:
        row = con.execute("SELECT trace,text FROM messages WHERE id=? AND role='assistant'",(mid,)).fetchone()
        if not row:
            raise HTTPException(404,"Answer unavailable")
        trace = json.loads(row[0])
        result = diagnose(trace,row[1],labels.expected,labels.relevant,labels.source_problem)
        trace.update(diagnosis=result,labels=labels.model_dump())
        con.execute("UPDATE messages SET trace=? WHERE id=?",(json.dumps(trace),mid))
        return result


@app.get("/api/failures/export")
def failures_export(w: Owned):
    # Allowlist fields. No question, answer, paths, source IDs, or timestamps.
    with w.history() as con:
        rows = con.execute("SELECT trace FROM messages JOIN votes ON votes.message=messages.id WHERE value=-1")
        exported=[]
        for row in rows:
            t=json.loads(row[0])
            diagnosis=t.get("diagnosis") or {"stage":"unconfirmed","verification":"thumbs-down without diagnosis"}
            exported.append({"stage":diagnosis["stage"],"verification":diagnosis["verification"],
                "route":t.get("route","unknown"),"status":t.get("status","unknown"),
                "retry_count":t.get("retry_count",0),"mode":t.get("mode","unknown")})
        return exported


@app.get("/api/chunks")
def chunk_map(w: Owned, document: str):
    from dataclasses import asdict
    with w.search.lock:
        w.search.refresh()
        return [{**asdict(c),"embedded":c.id in w.search.vectors} for c in w.search.index.chunks
                if c.metadata["document_id"] == document]


class Question(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    conversation: str = Field(max_length=64)
    previous_question: str = Field(default="", max_length=2000)
    scope: str = Field(default="", max_length=64)
    retry: str | None = Field(default=None,max_length=64)
    top_k: int = Field(default=5, ge=1, le=12)
    fusion_constant: int = Field(default=60, ge=1, le=1000)
    parent: bool = False
    rerank: bool = False
    experimental: bool = False
    recency: bool = False
    voice: bool = False
    save: bool = True
    general: bool = False
    turn_id: str = Field(default="", max_length=64)


@app.post("/api/chat/stream")
def chat_stream(request: Request, q: Question, w: Owned):
    if "text/event-stream" in request.headers.get("accept", ""):
        def stream():
            # Publish the validated final answer; provisional provider tokens may
            # be replaced by citation validation and cannot be retracted by this UI.
            for event in chat_events(q, w):
                if "messages" not in event:
                    continue
                answer = event["messages"][-1]
                trace = answer["trace"]
                chunks = [c for c in w.store.chunks() if not q.scope or c.metadata.get("document_id") == q.scope or c.id.startswith(q.scope[:16]+":")]
                indexes = {c.id: i for i, c in enumerate(chunks)}
                frames = [{"type":"context_selected", "chunk_indexes":[indexes[s["id"]] for s in answer["sources"] if s["id"] in indexes]}]
                if trace["status"] in {"refused", "clarification"}:
                    frames.append({"type":"refusal" if trace["status"] == "refused" else "clarify", "message":answer["text"], "answer":answer})
                else:
                    frames.extend([{"type":"gen_token", "text":answer["text"]},
                                   {"type":"gen_done", "citations":list(dict.fromkeys(re.findall(r"\[S\d+\]", answer["text"]))), "answer":answer}])
                for frame in frames:
                    yield "data: " + json.dumps(frame) + "\n\n"
        return StreamingResponse(stream(), media_type="text/event-stream")
    return StreamingResponse((json.dumps(event) + "\n" for event in chat_events(q, w)),
                             media_type="application/x-ndjson")


@app.post("/api/chat")
def chat(q: Question, w: Owned):
    for event in chat_events(q, w, streaming=False):
        if "messages" in event:
            return event["messages"]


def chat_events(q, w, streaming=True):
    # Serialize workspace turns so retries cannot double-submit to a provider.
    with w.chat_lock:
        key=(q.conversation,q.turn_id)
        if q.turn_id and key in w.turns:
            yield {"messages":w.turns[key]}
            return
        for event in _chat_events(q,w,streaming):
            if q.turn_id and "messages" in event:
                w.turns[key]=event["messages"]
                if len(w.turns)>64:w.turns.pop(next(iter(w.turns)))
            yield event


def _chat_events(q, w, streaming=True):
    from .intelligence import Options, intelligence
    from .session_search import MODEL_LOCK
    from .failures import diagnose
    from .routing import provider_ready
    started = perf_counter()

    with w.history() as con:
        if q.retry:
            previous = con.execute("""SELECT text FROM messages WHERE chat=? AND role='user'
                AND rowid < (SELECT rowid FROM messages WHERE chat=? AND id=?) ORDER BY rowid DESC LIMIT 1 OFFSET 1""",
                (q.conversation,q.conversation,q.retry)).fetchone()
        else:
            previous = con.execute("SELECT json_extract(trace,'$.rewritten') FROM messages WHERE chat=? AND role='assistant' ORDER BY rowid DESC LIMIT 1",
                                   (q.conversation,)).fetchone()
    previous = (previous[0] or "")[-1500:] if previous else ""
    with w.history() as con:
        recent = con.execute("SELECT id,trace FROM messages WHERE chat=? AND role='assistant' ORDER BY rowid DESC LIMIT 6", (q.conversation,)).fetchall()
    last_memory = json.loads(recent[0][1] or "{}").get("memory", {}) if recent else {}
    if last_memory.get("scope") != q.scope:
        previous = ""
    elif last_memory.get("last_entity") and re.search(r"\b(his|her|their|he|she)\b|^(profession|occupation|projects|education|experience|skills)[.!?]*$",q.text,re.I):
        previous = "Who is " + last_memory["last_entity"] + "?"
    options = Options(k=q.top_k, constant=q.fusion_constant, parent=q.parent, rerank=q.rerank, experimental=q.experimental, recency=q.recency, general=q.general)
    from .ollama import ready as ollama_ready
    hosted = (enabled("GENERATION_FREE_VERIFIED") and provider_ready()) or ollama_ready()
    from .conversation import intent as conversation_operation
    cacheable = not hosted and not q.retry and not conversation_operation(q.text)
    search = w.search
    with search.lock:
        search.refresh()
        index, version = search.index, search.version
        corpus = [c for c in index.chunks if not q.scope or c.metadata.get("document_id")==q.scope
                  or c.id.startswith(q.scope[:16]+":")]
        mode = "hybrid" if index.dense else "bm25"
        key = (w.runtime,w.owner,q.conversation,q.scope,version,"v9-intent-coverage",mode,options,q.text,previous)
        cached = search.answers.get(key) if cacheable else None
        if cached:
            search.cache_hits += 1
        else:
            search.cache_misses += 1
    def retrieve(query, diagnostics, opts):
        with MODEL_LOCK:
            hits = index.search(query,mode,opts.k * (2 if opts.rerank else 1),
                                [q.scope] if q.scope else None,diagnostics,opts.constant)
            return hits, mode
    if cached:
        result,sources,details = cached
        details = {**details,"cache":"hit","timings":{}, "llm_context":[]}
    else:
        with w.history() as con:
            recent_history=[]
            for row in con.execute("SELECT role,text,sources,trace FROM messages WHERE chat=? ORDER BY rowid DESC LIMIT 24",(q.conversation,)).fetchall()[::-1]:
                recent_history.append({**dict(row),"sources":[{**s,"available":any(c.id==s["id"] for c in index.chunks)} for s in json.loads(row["sources"])],"trace":json.loads(row["trace"] or "{}")})
        result, sources, details = yield from intelligence(q.text,previous,corpus,retrieve,options,hosted,streaming,conversation=recent_history)
        details["k"] = options.k
        if cacheable:
            with search.lock:
                if version == search.version:
                    search.answers[key] = result,sources,details
                    if len(search.answers)>64:
                        search.answers.popitem(last=False)
    subject = next((c.metadata.get("primary_subject") for c in corpus if c.id in details.get("context",[]) and c.metadata.get("primary_subject")), "")
    details["embedding_status"] = "available" if index.dense else "unavailable; lexical retrieval"
    details["memory"] = {"last_entity":subject if details.get("intent") in {"document_question","document_comparison","document_summary"} else last_memory.get("last_entity", "") if details.get("intent") in {"small_talk","application_identity","previous_answer_citations","previous_answer_simplification","previous_answer_expansion","conversation_summary"} else "", "last_document":q.scope, "last_topic":details["rewritten"][-300:], "scope":q.scope, "recent_turn_ids":[row[0] for row in recent]}
    details["timings"]={**details["timings"],"request_ms":round((perf_counter()-started)*1000,3)}
    details["diagnosis"] = diagnose(details,result)
    modality = "voice" if q.voice else "text"
    items = [dict(id=uuid4().hex, role=role, text=text, sources=refs, modality=modality, model=model,
                  created=datetime.now(timezone.utc).isoformat(), provider=details["provider"] if role=="assistant" else None)
             for role, text, refs, model in [("user", q.text, [], None),
             ("assistant", result, sources, details["model"])]]
    items[1]["trace"] = details
    items[1]["contract"] = answer_contract(result,sources,details)
    if q.save:
        with w.history() as con:
            con.execute("""INSERT INTO chats(id,title,updated,created) VALUES(?,?,?,?) ON CONFLICT(id) DO UPDATE SET updated=excluded.updated""",
                        (q.conversation, q.text[:60], *[datetime.now(timezone.utc).isoformat()]*2))
            if q.retry:
                m=items[-1]
                updated=con.execute("""UPDATE messages SET text=?,sources=?,model=?,provider=?,created=?
                    WHERE chat=? AND id=? AND role='assistant'""",
                    (m["text"],json.dumps(m["sources"]),m["model"],m["provider"],m["created"],q.conversation,q.retry))
                if not updated.rowcount:
                    raise ValueError("Message no longer exists")
                m["id"]=q.retry
                con.execute("DELETE FROM votes WHERE message=?",(q.retry,))
            else:
                con.executemany("INSERT INTO messages(id,chat,role,text,modality,sources,model,created,provider) VALUES(?,?,?,?,?,?,?,?,?)", [
                    (m["id"], q.conversation, m["role"], m["text"], modality, json.dumps(m["sources"]), m["model"],m["created"],m["provider"])
                    for m in items])
            con.execute("UPDATE messages SET trace=? WHERE id=?", (json.dumps(details),items[1]["id"]))
    yield {"messages": items}


@app.websocket("/api/voice/live")
async def voice(ws: WebSocket):
    if ws.cookies.get("rag_session") not in ws.app.state.workspaces.entries or ws.headers.get("origin") != f"http://{ws.headers.get('host')}" or not (live_ready() or enabled("RAG_LOCAL_SPEECH")):
        await ws.close(code=1008)
        return
    await ws.accept()
    url = "wss://generativelanguage.googleapis.com/ws/google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContent"
    try:
        if enabled("RAG_LOCAL_SPEECH"):
            from .local_speech import relay
            await relay(ws)
            return
        async with asyncio.timeout(300), websockets.connect(url, additional_headers={
            "x-goog-api-key": os.environ["GEMINI_API_KEY"]}, max_queue=4, open_timeout=8) as google:
            await google.send(json.dumps(cloud_setup([])))
            if "setupComplete" not in json.loads(await asyncio.wait_for(google.recv(), 8)):
                raise ValueError("Setup rejected")
            await ws.send_json({"type": "ready"})

            ending = asyncio.Event()

            async def send():
                while True:
                    packet = await ws.receive()
                    if packet["type"] == "websocket.disconnect":
                        return
                    frame = packet.get("bytes")
                    if packet.get("text") == "end":
                        ending.set()
                        await google.send(json.dumps({"realtimeInput": {"audioStreamEnd": True}}))
                        await asyncio.sleep(4)
                        return
                    if not frame or len(frame) > 4096 or len(frame) % 2:
                        raise ValueError("Invalid PCM frame")
                    await google.send(json.dumps({"realtimeInput": {"audio": {"mimeType": "audio/pcm;rate=16000",
                        "data": base64.b64encode(frame).decode("ascii")}}}))

            async def receive():
                async for raw in google:
                    message = json.loads(raw)
                    event = parse_cloud_message(raw)
                    if event:
                        await ws.send_json(event)
                        if event["type"] == "error":
                            return
                    if message.get("serverContent", {}).get("turnComplete"):
                        await ws.send_json({"type": "turn"})
                        if ending.is_set():
                            return
            tasks = [asyncio.create_task(f()) for f in (send, receive)]
            try:
                done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
                for task in done:
                    task.result()
            finally:
                for task in tasks:
                    task.cancel()
                await asyncio.gather(*tasks, return_exceptions=True)
    except Exception:
        with suppress(RuntimeError, OSError):
            await ws.send_json({"type":"error", "message":"Transcription session ended. Check access and quota."})
    finally:
        with suppress(RuntimeError, OSError, WebSocketDisconnect):
            await ws.close()


app.mount("/", StaticFiles(directory="frontend/dist", html=True), name="react")
