"""Process-lifetime storage. A held file lock distinguishes live and crashed runs."""
import fcntl
import os
import re
import shutil
import stat
import tempfile
from pathlib import Path
from uuid import uuid4


class Runtime:
    def __init__(self):
        root = Path(tempfile.gettempdir()) / f"rag-bridge-{os.getuid()}"
        root.mkdir(mode=0o700, exist_ok=True)
        info = root.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise RuntimeError("Unsafe runtime directory")
        with (root / "registry.lock").open("a") as registry:
            fcntl.flock(registry, fcntl.LOCK_EX)
            for path in root.iterdir():
                if not re.fullmatch(r"run-[0-9a-f]{32}", path.name) or path.is_symlink() or not path.is_dir():
                    continue
                marker = path / ".rag-bridge-runtime"
                if marker.is_symlink() or not marker.is_file():
                    continue
                with marker.open("r") as lock:
                    if lock.read() != path.name:
                        continue
                    try:
                        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    except BlockingIOError:
                        continue
                    shutil.rmtree(path)
            self.path = root / ("run-" + uuid4().hex)
            self.path.mkdir(mode=0o700)
            self.lock = (self.path / ".rag-bridge-runtime").open("x")
            fcntl.flock(self.lock, fcntl.LOCK_EX)
            self.lock.write(self.path.name)
            self.lock.flush()

    def close(self):
        if not self.lock.closed:
            shutil.rmtree(self.path)
            self.lock.close()
