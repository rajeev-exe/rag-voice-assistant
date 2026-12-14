"""Launch one Streamlit process, or run diagnostics and evaluation."""
import argparse
import asyncio
import importlib.util
import json
import os
import socket
import subprocess
import sys
from urllib.request import urlopen
from pathlib import Path
import websockets
from axiom.config import load_env, enabled


def _port_open(port):
    with socket.socket() as sock:
        sock.settimeout(0.5)
        return sock.connect_ex(("127.0.0.1", port)) == 0


async def _relay_healthy(port):
    for _ in range(60):
        try:
            async with websockets.connect(f"ws://127.0.0.1:{port}", proxy=None) as ws:
                await ws.send(json.dumps({"action": "start", "hints": []}))
                event = json.loads(await asyncio.wait_for(ws.recv(), timeout=15))
                if event.get("type") == "fallback":
                    event = json.loads(await asyncio.wait_for(ws.recv(), timeout=15))
                return event.get("type") in {"ready", "error"}
        except Exception:
            await asyncio.sleep(0.25)
    return False


def _app_healthy(port):
    try:
        with urlopen(f"http://127.0.0.1:{port}/_stcore/health", timeout=2) as response:
            return response.status == 200 and response.read().strip() == b"ok"
    except Exception:
        return False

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
    env = os.environ.copy()
    env['RAG_BRIDGE_MODE'] = args.command
    relay_port = 8502
    relay = None
    if not asyncio.run(_relay_healthy(relay_port)):
        if _port_open(relay_port):
            print(f"Port {relay_port} is occupied by a non-RAG Bridge relay.", file=sys.stderr)
            return 1
        relay = subprocess.Popen([sys.executable, '-m', 'axiom.dictation_server', '--port', str(relay_port)], env=env)
        if not asyncio.run(_relay_healthy(relay_port)):
            relay.terminate()
            relay.wait()
            print(f"Could not start the local relay on port {relay_port}.", file=sys.stderr)
            return 1
    if _app_healthy(args.port):
        print(f"RAG Bridge is already running at http://127.0.0.1:{args.port}.")
        return 0
    try:
        return subprocess.call([sys.executable, '-m', 'streamlit', 'run', 'app.py', '--server.address', '127.0.0.1', '--server.port', str(args.port), '--server.headless', 'true'], env=env)
    except KeyboardInterrupt:
        return 0
    finally:
        if relay:
            relay.terminate()
            try:
                relay.wait(timeout=5)
            except subprocess.TimeoutExpired:
                relay.kill()
                relay.wait()

if __name__ == '__main__':
    raise SystemExit(main())
