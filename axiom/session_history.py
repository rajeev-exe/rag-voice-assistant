"""SQLite history for one application-owned runtime directory."""
from contextlib import contextmanager
import sqlite3


class SessionHistory:
    def __init__(self, path):
        self.path = path
        path.touch(mode=0o600,exist_ok=False)
        with self.connect() as con:
            con.executescript("""
                CREATE TABLE chats(id TEXT PRIMARY KEY,title TEXT,updated TEXT,pinned INTEGER DEFAULT 0,created TEXT);
                CREATE TABLE messages(id TEXT PRIMARY KEY,chat TEXT REFERENCES chats(id) ON DELETE CASCADE,
                    role TEXT,text TEXT,modality TEXT,sources TEXT,model TEXT,created TEXT,provider TEXT, trace TEXT);
                CREATE TABLE scopes(chat TEXT PRIMARY KEY,document TEXT);
                CREATE TABLE votes(message TEXT PRIMARY KEY REFERENCES messages(id) ON DELETE CASCADE,value INTEGER);
            """)

    @contextmanager
    def connect(self):
        con = sqlite3.connect(self.path)
        con.row_factory = sqlite3.Row
        try:
            with con:
                con.execute("PRAGMA foreign_keys=ON")
                yield con
        finally:
            con.close()
