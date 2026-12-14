"""Launch the session-based React workspace, or run diagnostics and evaluation."""
import argparse
import importlib.util
import json
import os
import socket
import subprocess
import sys
from urllib.request import urlopen
from pathlib import Path
from axiom.config import load_env, enabled


def _port_open(port):
    with socket.socket() as sock:
        sock.settimeout(0.5)
        return sock.connect_ex(("127.0.0.1", port)) == 0


def main():
    load_env()
    parser = argparse.ArgumentParser(description='RAG Bridge launcher')
    parser.add_argument('command', choices=['ingest', 'query', 'voice', 'all', 'doctor', 'evaluate', 'test-providers'])
    parser.add_argument('--port', type=int, default=8501)
    args = parser.parse_args()
    if args.command == 'doctor':
        print('Python:', sys.version.split()[0])
        for name in ['pypdf', 'numpy', 'requests', 'streamlit', 'fastembed']:
            print(f'{name}:', 'available' if importlib.util.find_spec(name) else 'missing')
        print('Groq key:', 'configured' if os.getenv('GROQ_API_KEY') else 'not configured')
        print('OpenRouter key:', 'configured' if os.getenv('OPENROUTER_API_KEY') else 'not configured')
        print('External inference:', 'authorized' if enabled('ALLOW_EXTERNAL_INFERENCE') else 'disabled')
        print('Knowledge store:', 'available' if (Path('data/knowledge/chunks.json').exists() or Path('data/knowledge/snapshot.json').exists()) else 'not built')
        return 0
    if args.command == 'test-providers':
        from axiom.core import Chunk
        from axiom.routing import answer
        if not enabled('ALLOW_EXTERNAL_INFERENCE'):
            print('No request sent: external inference is disabled.')
            return 0
        _, trace = answer('Which animal is mentioned?', [(Chunk('test','public-test.txt',1,'A fox is an animal.'),1.0)])
        print('Provider:', trace['actual_provider'] or 'none', 'Model:', trace['actual_model'] or 'none')
        print('Attempts:', trace['attempts'])
        return 1 if trace['fallback'] else 0
    if args.command == 'evaluate':
        return subprocess.call([sys.executable, '-m', 'eval.compare'])
    if _port_open(args.port):
        try:
            with urlopen(f"http://127.0.0.1:{args.port}/api/health", timeout=2) as response:
                if json.load(response).get("application") == "rag-bridge-session":
                    print(f"RAG Bridge is already running at http://127.0.0.1:{args.port}")
                    return 0
        except (OSError, ValueError):
            pass
        print(f"Port {args.port} is in use.", file=sys.stderr)
        return 1
    if not Path("frontend/dist/index.html").exists():
        print("Build the React client with: (cd frontend && npm ci && npm run build)", file=sys.stderr)
        return 1
    os.execv(sys.executable,[sys.executable,"-m","uvicorn","axiom.platform_api:app",
                             "--host","127.0.0.1","--port",str(args.port),"--no-access-log"])

if __name__ == '__main__':
    raise SystemExit(main())
