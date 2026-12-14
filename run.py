"""Launch one Streamlit process, or run diagnostics and evaluation."""
import argparse
import importlib.util
import os
import subprocess
import sys
from pathlib import Path
from axiom.config import load_env, enabled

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
    relay = subprocess.Popen([sys.executable, '-m', 'axiom.dictation_server', '--port', '8502'], env=env)
    try:
        return subprocess.call([sys.executable, '-m', 'streamlit', 'run', 'app.py', '--server.address', '127.0.0.1', '--server.port', str(args.port), '--server.headless', 'true'], env=env)
    except KeyboardInterrupt:
        return 0
    finally:
        relay.terminate()
        try:
            relay.wait(timeout=5)
        except subprocess.TimeoutExpired:
            relay.kill()
            relay.wait()

if __name__ == '__main__':
    raise SystemExit(main())
