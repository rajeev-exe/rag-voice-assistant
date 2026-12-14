"""Single-user, loopback React application."""
import asyncio
import base64
import json
import os
import resource
from difflib import get_close_matches
from queue import Queue, Empty, Full
from threading import Thread
import re
from contextlib import asynccontextmanager, suppress
from datetime import datetime, timezone
from uuid import uuid4

import websockets
from fastapi import Body, FastAPI, File, Form, HTTPException, UploadFile, WebSocket
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.websockets import WebSocketDisconnect

from .config import PROFILES, enabled, load_env
from .reader import FILES, read_document
from .runtime import Runtime
from .generate import REFUSAL
from .session_search import SessionSearch
from .session_history import SessionHistory
from .dictation import cloud_setup, parse_cloud_message
from .excerpts import excerpts, terms
from .routing import generate_events, _answer_terms
from .voice import transcribe_audio, MAX_AUDIO_BYTES
from .store import MAX_BYTES, Store

load_env()
@asynccontextmanager
async def lifespan(app):
    global store, history, search
    runtime = Runtime()
    store = Store(runtime.path / "knowledge")
    search = SessionSearch(store)
    history = SessionHistory(runtime.path / "conversations.sqlite").connect
    try:
        yield
    finally:
        with search.lock:
            runtime.close()


app = FastAPI(lifespan=lifespan)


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
    if runtime_id and runtime_id != store.root.parent.name:
        return JSONResponse({"detail":"Session restarted"},status_code=409)
    if request.method not in {"GET", "HEAD"} and request.headers.get("origin") not in {
        None, str(request.base_url).rstrip("/")
    }:
        return JSONResponse({"detail": "Origin mismatch"}, status_code=403)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/api/diagnostics")
def diagnostics():
    return {"backendPeakMiB":round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,1),
            "retrieval":"Hybrid" if search.index.dense else "BM25", "warning":search.warning}


def live_ready():
    if os.getenv("GEMINI_STT_MODEL", "gemini-transcribe-live-1") != "gemini-transcribe-live-1":
        return False
    if os.getenv("ENABLE_LIVE_TRANSCRIPTION", "true").lower() not in {"true", "yes", "1"}:
        return False
    return all(enabled(flag) for flag in ("ALLOW_EXTERNAL_INFERENCE", "ALLOW_GEMINI_AUDIO",
               "ALLOW_GEMINI", "GEMINI_TRANSCRIBE_FREE_VERIFIED")) and bool(os.getenv("GEMINI_API_KEY"))


@app.get("/api/health")
def health():
    return {"recorded":recorded_ready(),"application":"rag-bridge-session", "runtime":store.root.parent.name, "readOnly": enabled("RAG_BRIDGE_READ_ONLY"), "liveConfigured": live_ready(), "profiles": list(PROFILES)}


def recorded_ready():
    return all(enabled(flag) for flag in ("ALLOW_EXTERNAL_INFERENCE","ALLOW_GROQ_AUDIO","GENERATION_FREE_VERIFIED")) and bool(os.getenv("GROQ_API_KEY"))


@app.post("/api/voice/recording")
def transcribe_recording(file: UploadFile = File()):
    if not recorded_ready():
        raise HTTPException(403,"Recorded transcription is disabled")
    try:
        return {"text":transcribe_audio(file.file.read(MAX_AUDIO_BYTES+1),"recording",file.content_type,os.environ["GROQ_API_KEY"])}
    except ValueError:
        raise HTTPException(422,"Recording is empty, too large or could not be transcribed") from None
    except Exception:
        raise HTTPException(502,"Recorded transcription service unavailable") from None


@app.get("/api/documents")
def documents():
    return store.documents()


@app.delete("/api/documents/{digest}")
def remove_document(digest: str):
    if enabled("RAG_BRIDGE_READ_ONLY"):
        raise HTTPException(403, "Document library is read-only")
    try:
        with search.lock:
            store.remove(digest)
            search.refresh()
    except ValueError:
        raise HTTPException(404, "Document unavailable") from None


@app.post("/api/documents")
def upload(file: UploadFile = File(), profile: str = Form()):
    if enabled("RAG_BRIDGE_READ_ONLY"):
        raise HTTPException(403, "Document library is read-only")
    if profile not in PROFILES:
        raise HTTPException(422, "Unknown profile")
    size, overlap = PROFILES[profile]
    try:
        return store.add(file.filename, file.file.read(MAX_BYTES + 1), size=size, overlap=overlap, profile=profile)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None


@app.post("/api/documents/stream")
def upload_stream(file: UploadFile = File(), profile: str = Form()):
    if enabled("RAG_BRIDGE_READ_ONLY"):
        raise HTTPException(403, "Document library is read-only")
    if profile not in PROFILES:
        raise HTTPException(422, "Unknown profile")
    data = file.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "Document exceeds 25 MiB")
    name = file.filename
    updates = Queue(maxsize=16)

    def emit(event):
        # Preserve recent progress without letting a disconnected viewer block ingestion.
        while True:
            try:
                updates.put_nowait(event)
                return
            except Full:
                with suppress(Empty):
                    updates.get_nowait()

    def ingest_file():
        try:
            size, overlap = PROFILES[profile]
            with search.lock:
                doc = store.add(name, data, size=size, overlap=overlap, profile=profile, on_progress=emit)
                search.refresh(emit)
                if search.warning:
                    emit({"stage":"warning","message":search.warning})
            emit({"stage":"ready","document":doc})
        except ValueError as exc:
            emit({"stage":"error","message":str(exc)})
        except Exception:
            emit({"stage":"error","message":"Document processing failed."})

    def stream():
        Thread(target=ingest_file, daemon=True).start()
        while True:
            event = updates.get()
            yield json.dumps(event) + "\n"
            if event["stage"] in {"ready", "error"}:
                break
    return StreamingResponse(stream(), media_type="application/x-ndjson")


@app.get("/api/conversations")
def conversations(search: str = ""):
    with history() as con:
        return [dict(row) for row in con.execute("""SELECT * FROM chats WHERE instr(lower(title),lower(?)) OR EXISTS
            (SELECT 1 FROM messages WHERE chat=chats.id AND instr(lower(text),lower(?))) ORDER BY pinned DESC,updated DESC""",
            (search[:200],search[:200]))]


@app.get("/api/conversations/{cid}")
def messages(cid: str):
    with history() as con:
        rows = con.execute("SELECT m.*, v.value AS feedback FROM messages m LEFT JOIN votes v ON v.message=m.id WHERE chat=? ORDER BY m.rowid", (cid,))
        available = {doc['id'][:16] for doc in store.documents()}
        return [{**row, "sources": [{**s, "available": s["id"].split(":")[0] in available}
                 for s in json.loads(row["sources"])]} for row in rows]


@app.put("/api/messages/{mid}/feedback")
def feedback(mid: str, value: int = Body(ge=-1,le=1)):
    with history() as con:
        if not con.execute("SELECT 1 FROM messages WHERE id=?", (mid,)).fetchone():
            raise HTTPException(404)
        con.execute("INSERT OR REPLACE INTO votes VALUES(?,?)", (mid,value))


@app.put("/api/conversations/{cid}/scope")
def set_scope(cid: str, document: str = Body(max_length=64)):
    with history() as con:
        con.execute("INSERT OR REPLACE INTO scopes VALUES(?,?)", (cid,document))


@app.get("/api/conversations/{cid}/scope")
def scope(cid: str):
    with history() as con:
        row=con.execute("SELECT document FROM scopes WHERE chat=?", (cid,)).fetchone()
        return row[0] if row else ""


class ChatChanges(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=120)
    pinned: bool | None = None


@app.patch("/api/conversations/{cid}")
def edit_chat(cid: str, changes: ChatChanges):
    with history() as con:
        con.execute("UPDATE chats SET title=coalesce(?,title),pinned=coalesce(?,pinned) WHERE id=?",
                    (changes.title, changes.pinned, cid))


@app.delete("/api/conversations/{cid}")
def delete(cid: str):
    with history() as con:
        con.execute("DELETE FROM chats WHERE id=?", (cid,))
        con.execute("DELETE FROM scopes WHERE chat=?", (cid,))


class Question(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    conversation: str = Field(max_length=64)
    previous_question: str = Field(default="", max_length=2000)
    scope: str = Field(default="", max_length=64)
    retry: str | None = Field(default=None,max_length=64)
    voice: bool = False
    save: bool = True


@app.post("/api/chat/stream")
def chat_stream(q: Question):
    return StreamingResponse((json.dumps(event) + "\n" for event in chat_events(q)),
                             media_type="application/x-ndjson")


@app.post("/api/chat")
def chat(q: Question):
    for event in chat_events(q, streaming=False):
        if "messages" in event:
            return event["messages"]


def chat_events(q, streaming=True):
    query = q.text
    followup = re.search(r"\b(it|those|that|these|they|them|simplify|simpler|elaborate|examples?)\b", query, re.I)
    if followup and q.previous_question:
        query += " " + q.previous_question
    greeting = re.fullmatch(r"(hi|hello|hey|thanks|thank you)[.! ]*", q.text.strip(), re.I)
    summary = re.search(r"\b(summary|summari[sz]e|overview)\b", query, re.I)
    hits,mode = ([], "none") if greeting else search.search(query,q.scope)
    # Normalize only the retrieval copy using unambiguous near-matches in scoped passages.
    vocabulary = set().union(*(terms(c.text) for c,_ in hits))
    for word in terms(query) - vocabulary:
        if len(word) >= 7 and word.isalpha():
            matches = get_close_matches(word, vocabulary, n=2, cutoff=.89)
            if len(matches) == 1:
                query = re.sub(r"\b"+re.escape(word)+r"\b",matches[0],query,flags=re.I)
    if not summary:
        hits = [(c,score) for c,score in hits if _answer_terms(query) & _answer_terms(c.text+" "+c.source)]
    result, trace = "", {}
    if greeting:
        hits = []
        result = "How can I help you explore your documents?"
    elif enabled("GENERATION_FREE_VERIFIED") and hits:
        result, trace = yield from generate_events(q.text + ("\nPrevious question: " + q.previous_question if followup and q.previous_question else ""), hits, streaming=streaming)
    if not greeting and not trace.get("actual_provider"):
        result = "\n\n".join(f"{s} [S{i}]" for i,(c,_) in enumerate(hits,1) for s in excerpts(query,c.text))
        # With weak overlap, an extract alone can imply support for a different subject.
        missing = _answer_terms(query) - {"role","position","require","required","procedure","information","give","detail","simplify","simpler","example","elaborate","make","simple"} - set().union(*(_answer_terms(c.text+" "+c.source) for c,_ in hits))
        if summary and hits:
            result = "\n\n".join(c.text[:400]+f" [S{i}]" for i,(c,_) in enumerate(hits[:3],1))
            missing.clear()
        if missing and hits:
            result = REFUSAL
    if result == REFUSAL or not result:
        topic = q.text.strip().rstrip("?.!")[:160]
        result = f'I couldn’t find enough information to answer “{topic}”.'
        if hits and terms(query) & terms(hits[0][0].source):
            hits = hits[:1]
            result += f" Would you like to explore the related document {hits[0][0].source} instead? [S1]"
        else:
            hits = []
            result += " You can upload a document that covers this topic."
    sources = [dict(id=c.id, source=c.source, page=c.page, passage=c.text, available=True,rank=i,score=score,method=mode)
               for i,(c,score) in enumerate(hits,1)]
    modality = "voice" if q.voice else "text"
    items = [dict(id=uuid4().hex, role=role, text=text, sources=refs, modality=modality, model=model,
                  created=datetime.now(timezone.utc).isoformat(), provider=trace.get("actual_provider") if role=="assistant" else None)
             for role, text, refs, model in [("user", q.text, [], None),
             ("assistant", result, sources, trace.get("actual_model") or "Local evidence")]]
    if q.save:
        with history() as con:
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
    yield {"messages": items}


@app.websocket("/api/voice/live")
async def voice(ws: WebSocket):
    if ws.headers.get("origin") != f"http://{ws.headers.get('host')}" or not live_ready():
        await ws.close(code=1008)
        return
    await ws.accept()
    url = "wss://generativelanguage.googleapis.com/ws/google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContent"
    try:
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
