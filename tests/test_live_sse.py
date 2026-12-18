"""Real consecutive API requests using an independently labelled synthetic source."""
import os
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from axiom.platform_api import app


def frames(response):
    import json
    return [json.loads(line[6:]) for line in response.text.splitlines() if line.startswith('data: ')]


class LiveSSETests(unittest.TestCase):
    def test_upload_chat_and_workspace_separation(self):
        with patch.dict(os.environ, {'ALLOW_EXTERNAL_INFERENCE':'false', 'GENERATION_FREE_VERIFIED':'false'}), patch('axiom.session_search.encoder', return_value=None), TestClient(app, base_url='http://localhost') as client:
            client.get('/api/health')
            response = client.post('/api/documents/stream', files={'file':('Synthetic.txt', b'Verification checks specified requirements. Inspection records last six years.')}, data={'profile':'High'}, headers={'accept':'text/event-stream'})
            self.assertEqual(response.status_code, 200)
            events = frames(response)
            types = [e['type'] for e in events]
            self.assertLess(types.index('extract_page'), types.index('chunk_created'))
            self.assertLess(types.index('chunk_created'), types.index('index_progress'))
            self.assertEqual(types[-1], 'ingest_ready')
            self.assertGreater(events[-1]['total_ms'], 0)
            chunk = next(e for e in events if e['type']=='chunk_created')
            self.assertEqual(chunk['index'], 0)
            self.assertGreater(chunk['token_count'], 0)
            for question in ['Explain verification.', 'What about inspection records?']:
                response = client.post('/api/chat/stream', json={'text':question,'conversation':'sse-test'}, headers={'accept':'text/event-stream'})
                self.assertEqual(response.status_code, 200)
                answer = frames(response)
                self.assertEqual(answer[0]['type'], 'context_selected')
                self.assertEqual(answer[-1]['type'], 'gen_done')
                self.assertTrue(answer[-1]['citations'])
            response = client.post('/api/chat/stream', json={'text':'What is the favourite food in this document?', 'conversation':'sse-test'}, headers={'accept':'text/event-stream'})
            self.assertEqual(frames(response)[-1]['type'], 'refusal')
            response = client.post('/api/documents/stream', files={'file':('bad.exe', b'bad')}, data={'profile':'High'}, headers={'accept':'text/event-stream'})
            self.assertEqual(frames(response)[-1]['type'], 'ingest_error')
            client.cookies.clear()
            self.assertEqual(client.get('/api/documents').status_code, 401)
            client.get('/api/health')
            self.assertEqual(client.get('/api/documents').json(), [])
