"""Launch one Streamlit process, or run diagnostics and evaluation."""
import argparse
import importlib.util
import os
import subprocess
import sys
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description='RAG Bridge launcher')
    parser.add_argument('command', choices=['ingest', 'query', 'voice', 'all', 'doctor', 'evaluate'])
    parser.add_argument('--port', type=int, default=8501)
    args = parser.parse_args()
    if args.command == 'doctor':
        print('Python:', sys.version.split()[0])
        for name in ['pypdf', 'numpy', 'requests', 'streamlit', 'fastembed']:
            print(f'{name}:', 'available' if importlib.util.find_spec(name) else 'missing')
        print('Groq key:', 'configured' if os.getenv('GROQ_API_KEY') else 'not configured')
        print('Knowledge store:', 'available' if (Path('data/knowledge/chunks.json').exists() or Path('data/knowledge/snapshot.json').exists()) else 'not built')
        return 0
    if args.command == 'evaluate':
        return subprocess.call([sys.executable, '-m', 'eval.compare'])
    env = os.environ.copy()
    env['RAG_BRIDGE_MODE'] = args.command
    try:
        return subprocess.call([sys.executable, '-m', 'streamlit', 'run', 'app.py', '--server.address', '127.0.0.1', '--server.port', str(args.port), '--server.headless', 'true'], env=env)
    except KeyboardInterrupt:
        return 0

if __name__ == '__main__':
    raise SystemExit(main())
