"""Local browser ownership. A capability cookie selects a server-created workspace."""
import secrets
from threading import RLock
from uuid import uuid4

from fastapi import HTTPException, Request
from .runtime import Runtime
from .config import enabled
from .session_history import SessionHistory
from .session_search import SessionSearch
from .store import Store


class Workspace:
    def __init__(self, runtime):
        self.chat_lock=RLock()
        self.turns={}
        self.owner = uuid4().hex
        self.session = uuid4().hex
        self.runtime = runtime.path.name
        root = runtime.path / self.session
        self.store = Store(root / "knowledge", identity={
            "runtime_id": self.runtime, "owner_id": self.owner, "tenant_id": self.owner,
            "session_id": self.session, "role": None, "department": None})
        self.history = SessionHistory(root / "history.sqlite").connect
        self.search = SessionSearch(self.store)
        if enabled("RAG_BRIDGE_READ_ONLY"):
            self.store.add("Demo maintenance.txt",b"Calibration requires a quartz oscillator. Inspection records are retained for six years.",
                           prepare=self.search.prepare)


class Workspaces:
    def __init__(self):
        self.runtime = Runtime()
        self.entries = {}
        self.lock = RLock()

    def open(self, token):
        with self.lock:
            if token not in self.entries:
                token = secrets.token_urlsafe(32)
                self.entries[token] = Workspace(self.runtime)
            return token, self.entries[token]

    def close(self):
        self.runtime.close()
        self.entries.clear()


def workspace(request: Request):
    entry = request.app.state.workspaces.entries.get(request.cookies.get("rag_session"))
    if entry is None:
        raise HTTPException(401, "Open the workspace first")
    return entry
