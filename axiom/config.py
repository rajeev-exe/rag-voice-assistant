"""Small local configuration loader; environment overrides the optional .env file."""
import os
import shlex
from pathlib import Path

PROFILES = {'Low': (350, 40), 'Medium': (220, 35), 'High': (180, 35), 'High Precision': (120, 40)}

def load_env(path='.env'):
    p = Path(path)
    if not p.exists(): return
    for raw in p.read_text(encoding='utf-8').splitlines():
        line = raw.strip()
        if not line or line.startswith('#') or '=' not in line: continue
        key, value = line.split('=', 1)
        key = key.strip()
        if not key.isidentifier(): continue
        try:
            tokens = shlex.split(value, comments=True)
        except ValueError:
            raise ValueError(f'Invalid configuration syntax for {key}') from None
        value = ' '.join(tokens)
        if not os.environ.get(key):
            os.environ[key] = value

def enabled(name):
    return os.getenv(name, '').lower() in {'1', 'true', 'yes'}


def cloud_authorized():
    return enabled('ALLOW_EXTERNAL_INFERENCE') and enabled('ALLOW_GEMINI_LIVE')
