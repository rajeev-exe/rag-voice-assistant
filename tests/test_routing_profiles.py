import os
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock
import requests
from axiom.config import PROFILES, load_env
from axiom.core import Chunk, ingest
from axiom.routing import answer, EVIDENCE_ONLY, current_gemini_model
from axiom.generate import REFUSAL
from axiom.store import Store

class RoutingTests(unittest.TestCase):
    def setUp(self): self.hits=[(Chunk('1','public.txt',1,'Public evidence about verification.'),1)]
    @patch('axiom.routing.requests.post')
    @patch.dict(os.environ, {'ALLOW_EXTERNAL_INFERENCE':'true','ALLOW_GROQ':'true','GROQ_API_KEY':'dummy','ALLOW_OPENROUTER':'false'}, clear=True)
    def test_provider_refusal_recovers_exact_supported_definition(self, post):
        post.return_value=Mock(status_code=200,
            json=lambda:{'choices':[{'message':{'content':REFUSAL}}]})
        hits=[(Chunk('1','nasa.pdf',13,'At NASA, “systems engineering” is defined as a methodical, multi-disciplinary approach for the design, realization, technical management, operations, and retirement of a system.'),0.9)]
        text,trace=answer('How does NASA define systems engineering?',hits)
        self.assertEqual(text, REFUSAL)
        self.assertFalse(trace['fallback'])

    @patch('axiom.routing.requests.post')
    @patch.dict(os.environ, {'ALLOW_EXTERNAL_INFERENCE':'true','ALLOW_GROQ':'true','GROQ_API_KEY':'dummy','ALLOW_OPENROUTER':'false'}, clear=True)
    def test_resume_evidence_reaches_provider_for_internships_skills_and_education(self, post):
        post.return_value=Mock(status_code=200,
            json=lambda:{'choices':[{'message':{'content':'Resume answer [S1] [S2] [S3]'}}]})
        hits=[
            (Chunk('1','resume.txt',1,'Cyber Security Intern at NSIC.'),0.1),
            (Chunk('2','resume.txt',1,'Technical Skills: Python, Java and SQL.'),0.1),
            (Chunk('3','resume.txt',1,'Education: Computer Science undergraduate.'),0.1),
        ]
        text,_=answer('What internships, skills and education are in my resume?',hits)
        payload=json.loads(post.call_args.kwargs['json']['messages'][1]['content'])
        evidence=' '.join(item['text'] for item in payload['evidence'])
        self.assertEqual(text,'Resume answer [S1] [S2] [S3]')
        self.assertIn('Cyber Security Intern',evidence)
        self.assertIn('Python, Java and SQL',evidence)
        self.assertIn('Computer Science undergraduate',evidence)

    @patch('axiom.routing.requests.post')
    @patch.dict(os.environ, {'ALLOW_EXTERNAL_INFERENCE':'true','ALLOW_GROQ':'true','GROQ_API_KEY':'dummy','ALLOW_OPENROUTER':'false'}, clear=True)
    def test_nasa_definition_is_answered_from_evidence(self, post):
        post.return_value=Mock(status_code=200,
            json=lambda:{'choices':[{'message':{'content':'NASA defines systems engineering as a methodical, multi-disciplinary approach [S1]'}}]})
        hits=[(Chunk('1','nasa.pdf',13,'NASA defines systems engineering as a methodical, multi-disciplinary approach.'),0.1)]
        text,_=answer('How does NASA define systems engineering?',hits)
        self.assertEqual(text,'NASA defines systems engineering as a methodical, multi-disciplinary approach [S1]')

    @patch('axiom.routing.requests.post')
    @patch.dict(os.environ, {'ALLOW_EXTERNAL_INFERENCE':'true','ALLOW_GROQ':'true','GROQ_API_KEY':'dummy','ALLOW_OPENROUTER':'false'}, clear=True)
    def test_two_files_are_sent_together(self, post):
        post.return_value=Mock(status_code=200,
            json=lambda:{'choices':[{'message':{'content':'Combined answer [S1] [S2]'}}]})
        hits=[
            (Chunk('1','resume.txt',1,'Python and SQL skills.'),0.1),
            (Chunk('2','nasa.pdf',13,'Systems engineering is a methodical approach.'),0.1),
        ]
        answer('Compare the resume and NASA definition.',hits)
        payload=json.loads(post.call_args.kwargs['json']['messages'][1]['content'])
        self.assertEqual([item['source'] for item in payload['evidence']],['resume.txt','nasa.pdf'])

    def test_unsupported_question_with_no_evidence_is_refused(self):
        text,trace=answer('What is the price of a museum ticket?',[])
        self.assertEqual(text,REFUSAL)
        self.assertTrue(trace['fallback'])

    @patch('axiom.routing.requests.post')
    @patch.dict(os.environ, {'ALLOW_EXTERNAL_INFERENCE':'true','ALLOW_GROQ':'true','GROQ_API_KEY':'dummy','ALLOW_OPENROUTER':'false'}, clear=True)
    def test_related_evidence_does_not_answer_unsupported_salary(self, post):
        post.return_value=Mock(status_code=200,
            json=lambda:{'choices':[{'message':{'content':REFUSAL}}]})
        hits=[(Chunk('1','nasa.pdf',13,'NASA defines systems engineering as a methodical, multi-disciplinary approach for design and retirement of a system.'),0.9)]
        text,_=answer('What is the salary of a NASA systems engineer?',hits)
        self.assertEqual(text,REFUSAL)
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
            extraction=[e for e in events if e["stage"]=="extraction"]
            chunking=[e for e in events if e["stage"]=="chunking"]
            self.assertEqual(extraction,[{'stage':'extraction','page':1,'total_pages':1,'chunks':0}])
            self.assertEqual(chunking,[{'stage':'chunking','page':1,'total_pages':1,'chunks':1,'sample':'alpha beta gamma'}])
            self.assertTrue(any(e["stage"]=="chunk_created" for e in events))
            self.assertEqual(len(chunks),1)
    def test_environment_precedence(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, {'GROQ_MODEL':'existing'},clear=True):
            p=Path(d)/'.env'; p.write_text('GROQ_MODEL=override\nALLOW_GROQ=false\n')
            load_env(p); self.assertEqual(os.environ['GROQ_MODEL'],'existing'); self.assertEqual(os.environ['ALLOW_GROQ'],'false')

    def test_empty_environment_value_is_filled_from_env_file(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, {'GROQ_API_KEY':''},clear=True):
            p=Path(d)/'.env'; p.write_text('GROQ_API_KEY=from-file\n')
            load_env(p); self.assertEqual(os.environ['GROQ_API_KEY'],'from-file')

    def test_deprecated_gemini_model_falls_back_to_current_free_flash(self):
        with patch.dict(os.environ, {'GEMINI_MODEL':'gemini-2.5-flash'}, clear=True):
            self.assertEqual(current_gemini_model(),'gemini-3.8-flash')

    @patch('axiom.routing.requests.post')
    @patch.dict(os.environ, {'ALLOW_EXTERNAL_INFERENCE':'true','ALLOW_GROQ':'false','ALLOW_GEMINI':'true','GEMINI_API_KEY':'dummy','GEMINI_MODEL':'gemini-2.5-flash','ALLOW_OPENROUTER':'false'}, clear=True)
    def test_gemini_generation_uses_current_free_flash(self, post):
        post.return_value=Mock(status_code=200, json=lambda:{
            'model':'gemini-3.8-flash',
            'candidates':[{'content':{'parts':[{'text':'Rajeev Gandhi is a software engineer [S1]'}]}}],
        })
        text,trace=answer('Who is Rajeev Gandhi?',self.hits)
        self.assertEqual(text,'Rajeev Gandhi is a software engineer [S1]')
        self.assertEqual(trace['actual_provider'],'gemini')
        self.assertEqual(trace['actual_model'],'gemini-3.8-flash')
        self.assertIn('models/gemini-3.8-flash:generateContent',post.call_args.args[0])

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
