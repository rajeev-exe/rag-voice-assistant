import os
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock
import requests
from axiom.config import PROFILES, load_env
from axiom.core import Chunk, ingest
from axiom.routing import answer, EVIDENCE_ONLY
from axiom.store import Store

class RoutingTests(unittest.TestCase):
    def setUp(self): self.hits=[(Chunk('1','public.txt',1,'Public evidence about verification.'),1)]
    @patch('axiom.routing.requests.post')
    @patch.dict(os.environ, {'ALLOW_EXTERNAL_INFERENCE':'true','ALLOW_GROQ':'true','GROQ_API_KEY':'dummy','ALLOW_OPENROUTER':'false'}, clear=True)
    def test_provider_refusal_recovers_exact_supported_definition(self, post):
        post.return_value=Mock(status_code=200,
            json=lambda:{'choices':[{'message':{'content':'I could not find sufficient evidence in the selected documents.'}}]})
        hits=[(Chunk('1','nasa.pdf',13,'At NASA, “systems engineering” is defined as a methodical, multi-disciplinary approach for the design, realization, technical management, operations, and retirement of a system.'),0.9)]
        text,trace=answer('How does NASA define systems engineering?',hits)
        self.assertIn('methodical, multi-disciplinary approach',text)
        self.assertIn('[S1]',text)
        self.assertFalse(trace['fallback'])

    def test_unsupported_question_with_no_evidence_is_refused(self):
        text,trace=answer('What is the price of a museum ticket?',[])
        self.assertEqual(text,'I could not find sufficient evidence in the selected documents.')
        self.assertTrue(trace['fallback'])

    @patch('axiom.routing.requests.post')
    @patch.dict(os.environ, {'ALLOW_EXTERNAL_INFERENCE':'true','ALLOW_GROQ':'true','GROQ_API_KEY':'dummy','ALLOW_OPENROUTER':'false'}, clear=True)
    def test_related_evidence_does_not_answer_unsupported_salary(self, post):
        post.return_value=Mock(status_code=200,
            json=lambda:{'choices':[{'message':{'content':'I could not find sufficient evidence in the selected documents.'}}]})
        hits=[(Chunk('1','nasa.pdf',13,'NASA defines systems engineering as a methodical, multi-disciplinary approach for design and retirement of a system.'),0.9)]
        text,_=answer('What is the salary of a NASA systems engineer?',hits)
        self.assertEqual(text,'I could not find sufficient evidence in the selected documents.')
    @patch('axiom.routing.requests.post')
    @patch.dict(os.environ, {'ALLOW_EXTERNAL_INFERENCE':'false','ALLOW_GROQ':'true','GROQ_API_KEY':'dummy'}, clear=True)
    def test_disabled_external_never_transmits(self, post):
        text,trace=answer('question',self.hits)
        self.assertEqual(text,EVIDENCE_ONLY); self.assertTrue(trace['fallback']); post.assert_not_called()
    @patch('axiom.routing.requests.post')
    @patch.dict(os.environ, {'ALLOW_EXTERNAL_INFERENCE':'true','ALLOW_GROQ':'true','GROQ_API_KEY':'dummy','ALLOW_OPENROUTER':'false','OPENROUTER_API_KEY':'dummy'}, clear=True)
    def test_unauthorized_secondary_does_not_receive_evidence(self, post):
        post.side_effect=requests.Timeout()
        _,trace=answer('question',self.hits)
        self.assertEqual(post.call_count,1); self.assertTrue(trace['fallback'])
    @patch('axiom.routing.requests.post')
    @patch.dict(os.environ, {'ALLOW_EXTERNAL_INFERENCE':'true','ALLOW_OPENROUTER':'true','OPENROUTER_API_KEY':'dummy','OPENROUTER_MODEL':'some/paid-model'}, clear=True)
    def test_paid_openrouter_model_rejected(self, post):
        _,trace=answer('question',self.hits)
        post.assert_not_called(); self.assertTrue(trace['fallback'])
    @patch('axiom.routing.requests.post')
    @patch.dict(os.environ, {'ALLOW_EXTERNAL_INFERENCE':'true','ALLOW_OPENROUTER':'true','OPENROUTER_API_KEY':'dummy'}, clear=True)
    def test_free_router_price_limit_and_actual_model(self, post):
        post.return_value=Mock(json=lambda: {'model':'provider/actual:free','choices':[{'message':{'content':'Answer [S1]'}}]})
        text,trace=answer('question',self.hits)
        self.assertEqual(text,'Answer [S1]'); self.assertEqual(trace['actual_model'],'provider/actual:free')
        self.assertEqual(post.call_args.kwargs['json']['provider']['max_price'],{'prompt':0,'completion':0})
    @patch('axiom.routing.requests.post')
    @patch.dict(os.environ, {'ALLOW_EXTERNAL_INFERENCE':'true','ALLOW_GROQ':'true','GROQ_API_KEY':'dummy','ALLOW_OPENROUTER':'true','OPENROUTER_API_KEY':'dummy'}, clear=True)
    def test_authorized_fallback_after_rate_limit(self, post):
        response=Mock(); response.status_code=429
        first=Mock(); first.raise_for_status.side_effect=requests.HTTPError(response=response)
        second=Mock(json=lambda: {'model':'test:free','choices':[{'message':{'content':'Answer [S1]'}}]})
        post.side_effect=[first,second]
        text,trace=answer('question',self.hits)
        self.assertEqual(text,'Answer [S1]')
        self.assertEqual(trace['actual_provider'],'openrouter')
        self.assertEqual(trace['attempts'][0]['error'],'http_429')
    def test_profiles_are_valid_and_differ(self):
        self.assertEqual(len(set(PROFILES.values())),4)
        for size,overlap in PROFILES.values(): self.assertTrue(0 <= overlap < size)
    def test_ingestion_emits_real_page_and_chunk_counts(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'example.txt'; p.write_text('alpha beta gamma',encoding='utf-8'); events=[]
            chunks=ingest(p,size=2,overlap=1,on_progress=events.append)
            self.assertEqual(events,[{'stage':'extraction','page':1,'total_pages':1,'chunks':0}, {'stage':'chunking','page':1,'total_pages':1,'chunks':2,'sample':'beta gamma'}])
            self.assertEqual(len(chunks),2)
    def test_environment_precedence(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, {'GROQ_MODEL':'existing'},clear=True):
            p=Path(d)/'.env'; p.write_text('GROQ_MODEL=override\nALLOW_GROQ=false\n')
            load_env(p); self.assertEqual(os.environ['GROQ_MODEL'],'existing'); self.assertEqual(os.environ['ALLOW_GROQ'],'false')

    def test_vector_metadata_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            store=Store(d); store.add('a.txt',b'alpha')
            (Path(d)/'vectors.npy').write_bytes(b'vectors')
            (Path(d)/'vectors.json').write_text(json.dumps({'model':'wrong','chunk_fingerprint':'wrong'}))
            self.assertFalse(store.vectors_valid())

    def test_profile_is_recorded_with_new_document(self):
        with tempfile.TemporaryDirectory() as d:
            store=Store(d)
            store.add('a.txt',b'alpha beta',size=220,overlap=35,profile='Medium')
            doc=Store(d).documents()[0]
            self.assertEqual((doc['profile'],doc['chunk_size'],doc['overlap']),('Medium',220,35))
