"""Single-user, loopback React application."""
import asyncio
import base64
import json
import os
import sqlite3
from queue import Queue, Empty, Full
from threading import Thread
import re
from contextlib import contextmanager, suppress
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import websockets
from fastapi import FastAPI, File, Form, HTTPException, UploadFile, WebSocket
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .config import PROFILES, enabled, load_env
from .core import BM25
from .dictation import cloud_setup, parse_cloud_message
from .excerpts import excerpts, terms
from .routing import generate_events
from .store import MAX_BYTES, Store

load_env()
store = Store(os.getenv("RAG_LIBRARY", "data/knowledge"))
db = store.root.parent / "conversations.sqlite"
app = FastAPI()
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])


@app.middleware("http")
async def origin_check(request, call_next):
    if request.method not in {"GET", "HEAD"} and request.headers.get("origin") not in {
        None, str(request.base_url).rstrip("/")
    }:
        return JSONResponse({"detail": "Origin mismatch"}, status_code=403)
    return await call_next(request)


@contextmanager
def history():
    db.touch(mode=0o600, exist_ok=True)
    connection = sqlite3.connect(db)
    connection.row_factory = sqlite3.Row
    try:
        with connection:
            connection.execute("PRAGMA foreign_keys=ON")
            connection.execute("CREATE TABLE IF NOT EXISTS chats(id TEXT PRIMARY KEY,title TEXT,updated TEXT,pinned INTEGER DEFAULT 0,created TEXT)")
            columns = {r[1] for r in connection.execute("PRAGMA table_info(chats)")}
            if "pinned" not in columns:
                connection.execute("ALTER TABLE chats ADD COLUMN pinned INTEGER DEFAULT 0")
            if "created" not in columns:
                connection.execute("ALTER TABLE chats ADD COLUMN created TEXT")
                connection.execute("UPDATE chats SET created=updated")
            connection.execute("""CREATE TABLE IF NOT EXISTS messages(id TEXT PRIMARY KEY,chat TEXT REFERENCES chats(id)
                ON DELETE CASCADE, role TEXT, text TEXT, modality TEXT, sources TEXT, model TEXT)""")
            message_columns = {r[1] for r in connection.execute("PRAGMA table_info(messages)")}
            for field in ("created", "provider"):
                if field not in message_columns:
                    connection.execute(f"ALTER TABLE messages ADD COLUMN {field} TEXT")
            yield connection
    finally:
        connection.close()


def live_ready():
    if os.getenv("GEMINI_STT_MODEL", "gemini-transcribe-live-1") != "gemini-transcribe-live-1":
        return False
    if os.getenv("ENABLE_LIVE_TRANSCRIPTION", "true").lower() not in {"true", "yes", "1"}:
        return False
    return all(enabled(flag) for flag in ("ALLOW_EXTERNAL_INFERENCE", "ALLOW_GEMINI_AUDIO",
               "ALLOW_GEMINI", "GEMINI_TRANSCRIBE_FREE_VERIFIED")) and bool(os.getenv("GEMINI_API_KEY"))


@app.get("/api/health")
def health():
    return {"readOnly": enabled("RAG_BRIDGE_READ_ONLY"), "liveConfigured": live_ready(), "profiles": list(PROFILES)}


@app.get("/api/documents")
def documents():
    return store.documents()


@app.delete("/api/documents/{digest}")
def remove_document(digest: str):
    if enabled("RAG_BRIDGE_READ_ONLY"):
        raise HTTPException(403, "Document library is read-only")
    try:
        store.remove(digest)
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
            doc = store.add(name, data, size=size, overlap=overlap, profile=profile, on_progress=emit)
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
        rows = con.execute("SELECT * FROM messages WHERE chat=? ORDER BY rowid", (cid,))
        available = {doc['id'][:16] for doc in store.documents()}
        return [{**row, "sources": [{**s, "available": s["id"].split(":")[0] in available}
                 for s in json.loads(row["sources"])]} for row in rows]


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


class Question(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    conversation: str = Field(max_length=64)
    previous_question: str = Field(default="", max_length=2000)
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
    chunks = store.chunks()
    query = q.text
    if re.search(r"\b(it|those|that|these|they|them)\b", query, re.I) and q.previous_question:
        query += " " + q.previous_question
    hits = [(chunks[i], score) for i, score in BM25(chunks).search(query, 5)
            if terms(query) & terms(chunks[i].text)]
    sources = [dict(id=c.id, source=c.source, page=c.page, passage=c.text, available=True) for c, _ in hits]
    result, trace = "", {}
    if enabled("GENERATION_FREE_VERIFIED"):
        result, trace = yield from generate_events(query, hits, streaming=streaming)
    if not trace.get("actual_provider"):
        result = "\n\n".join(f"{s} [S{i}]" for i, (c, _) in enumerate(hits, 1)
                             for s in excerpts(query, c.text)) or "I could not find supporting evidence."
    modality = "voice" if q.voice else "text"
    items = [dict(id=uuid4().hex, role=role, text=text, sources=refs, modality=modality, model=model,
                  created=datetime.now(timezone.utc).isoformat(), provider=trace.get("actual_provider") if role=="assistant" else None)
             for role, text, refs, model in [("user", q.text, [], None),
             ("assistant", result, sources, trace.get("actual_model") or "Local evidence")]]
    if q.save:
        with history() as con:
            con.execute("""INSERT INTO chats(id,title,updated,created) VALUES(?,?,?,?) ON CONFLICT(id) DO UPDATE SET updated=excluded.updated""",
                        (q.conversation, q.text[:60], *[datetime.now(timezone.utc).isoformat()]*2))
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
        with suppress(RuntimeError, OSError):
            await ws.close()


app.mount("/", StaticFiles(directory="frontend/dist", html=True), name="react")
