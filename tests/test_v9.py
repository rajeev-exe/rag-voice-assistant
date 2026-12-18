"""V9 regression labels are fixture facts, never production answer templates."""
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock
from zipfile import ZipFile
from fastapi.testclient import TestClient
from axiom.platform_api import app
from axiom.core import ingest, Chunk
from axiom.hygiene import retrieval_chunks, LEADERS
from axiom.intent import classify, calculate
from axiom.ollama import complete


def docx(text):
    output=io.BytesIO()
    with ZipFile(output,'w') as z:
        z.writestr('word/document.xml', '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>'+text+'</w:t></w:r></w:p></w:body></w:document>')
    return output.getvalue()


class V9Tests(unittest.TestCase):
    def client(self):
        return TestClient(app,base_url='http://localhost')

    def test_real_consecutive_profile_and_scope(self):
        # Independent synthetic person/title/project facts.
        resume=b'# Elena Vale\n\n# Data Engineer\n\n# Professional Summary\n\nElena Vale is a final-year mathematics student.\n\n# Projects\n\nElena built the Cedar scheduling tool.\n\n# Education\n\nBachelor of Mathematics.\n\n# Technical Skills\n\nPython and SQL.'
        with patch.dict(os.environ,ALLOW_EXTERNAL_INFERENCE='false',GENERATION_FREE_VERIFIED='false',OLLAMA_ENABLED='false'),patch('axiom.session_search.encoder',return_value=None),self.client() as c:
            c.get('/api/health')
            for question in ['Who are you?','Tell me a joke','What is 2 + 2?','Bitcoin price today']:
                a=c.post('/api/chat',json={'text':question,'conversation':'persona','general':True}).json()[-1]
                self.assertEqual(a['trace']['status'],'answered')
                self.assertFalse(a['sources'])
                self.assertNotIn('[S',a['text'])
            self.assertEqual(c.post('/api/chat',json={'text':'What is 2 + 2?','conversation':'math','general':True}).json()[-1]['text'],"This isn't from your documents: 4")
            d=c.post('/api/documents',files={'file':('Independent resume.md',resume)},data={'profile':'High'}).json()
            def ask(text,chat='resume'):
                r=c.post('/api/chat',json={'text':text,'conversation':chat,'scope':d['document_id']})
                self.assertEqual(r.status_code,200)
                return r.json()[-1]
            first=ask('Who is Elena Vale?')
            self.assertEqual(first['trace']['status'],'answered')
            second=ask('What is her profession and what projects has she built?')
            self.assertIn('Data Engineer',second['text']);self.assertIn('Cedar',second['text'])
            self.assertEqual(second['trace']['status'],'answered')
            self.assertIn('Elena Vale',second['trace']['rewritten'])
            self.assertIn('fallback',second['text'])
            self.assertEqual(ask('What is her favourite food?')['trace']['status'],'refused')
            self.assertEqual(ask('What is her profession?','independent')['trace']['status'],'clarification')
            self.assertEqual(ask('Who is Elina Vale?')['trace']['status'],'clarification')
            self.assertIn('profession',ask('What is her porfesstion?')['trace']['normalized'])

    def test_utf8_utf16_markdown_docx_and_pdf_through_api(self):
        from pypdf import PdfWriter
        # Minimal valid PDF with actual content stream, no external tooling.
        from pypdf.generic import DecodedStreamObject, NameObject, DictionaryObject
        pdf=PdfWriter(); page=pdf.add_blank_page(width=300,height=300)
        font=DictionaryObject({NameObject('/Type'):NameObject('/Font'),NameObject('/Subtype'):NameObject('/Type1'),NameObject('/BaseFont'):NameObject('/Helvetica')})
        page[NameObject('/Resources')]=DictionaryObject({NameObject('/Font'):DictionaryObject({NameObject('/F1'):pdf._add_object(font)})})
        stream=DecodedStreamObject();stream.set_data(b'BT /F1 12 Tf 20 200 Td (The inspection code is ORION-74.) Tj ET');page[NameObject('/Contents')]=pdf._add_object(stream)
        output=io.BytesIO();pdf.write(output)
        cases=[('utf8.txt',b'The inspection code is ORION-74.'),('utf16.txt','The inspection code is ORION-74.'.encode('utf-16')),('guide.md',b'# Inspection\n\nThe inspection code is ORION-74.'),('guide.docx',docx('The inspection code is ORION-74.')),('guide.pdf',output.getvalue())]
        with patch.dict(os.environ,ALLOW_EXTERNAL_INFERENCE='false',GENERATION_FREE_VERIFIED='false',OLLAMA_ENABLED='false'),patch('axiom.session_search.encoder',return_value=None),self.client() as c:
            c.get('/api/health')
            for name,data in cases:
                with self.subTest(name=name):
                    r=c.post('/api/documents',files={'file':(name,data)},data={'profile':'High'})
                    self.assertEqual(r.status_code,200,r.text)
                    a=c.post('/api/chat',json={'text':'What is the inspection code?','conversation':name,'scope':r.json()['document_id']}).json()[-1]
                    self.assertIn('ORION-74',a['text']);self.assertTrue(a['sources'])
            r=c.post('/api/documents',files={'file':('binary.txt',b'abc\x00def')},data={'profile':'High'})
            self.assertEqual(r.status_code,422)

    @unittest.skipUnless(Path('data/nasa_systems_engineering_handbook.pdf').exists(),'Local NASA PDF absent')
    def test_real_nasa_navigation_and_phase_purposes(self):
        from pypdf import PdfReader,PdfWriter
        original=PdfReader('data/nasa_systems_engineering_handbook.pdf');pdf=PdfWriter()
        for physical in [7,38,40]:pdf.add_page(original.pages[physical-1])
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'handbook.pdf';pdf.write(path)
            raw=ingest(path);selected=retrieval_chunks(raw)
            self.assertTrue(any(c.page==1 for c in raw))
            self.assertFalse(any(c.page==1 for c in selected))
            self.assertFalse(any(LEADERS.search(c.text) for c in selected))
            self.assertTrue(any('detailed design' in c.text.lower() for c in selected if c.page==2))
            self.assertTrue(any('integration' in c.text.lower() for c in selected if c.page==3))
            with patch.dict(os.environ,ALLOW_EXTERNAL_INFERENCE='false',GENERATION_FREE_VERIFIED='false',OLLAMA_ENABLED='false'),patch('axiom.session_search.encoder',return_value=None),self.client() as c:
                c.get('/api/health')
                d=c.post('/api/documents',files={'file':('handbook.pdf',path.read_bytes())},data={'profile':'High'}).json()
                a=c.post('/api/chat',json={'text':"Compare Phase C and Phase D of NASA's project life cycle.",'conversation':'nasa','scope':d['document_id']}).json()[-1]
                self.assertEqual(a['trace']['status'],'answered')
                self.assertEqual({s['page'] for s in a['sources']},{2,3})
                self.assertIn('Phase C:',a['text']);self.assertIn('Phase D:',a['text'])
                self.assertNotRegex(a['text'],r'\.\s*\.\s*\.')


    def test_ollama_disabled_and_loopback_cpu_only(self):
        with patch.dict(os.environ,OLLAMA_ENABLED='false'),patch('axiom.ollama.requests.post') as post:
            with self.assertRaises(ValueError):complete([])
            post.assert_not_called()
        with patch.dict(os.environ,OLLAMA_ENABLED='true',OLLAMA_MODEL='already-installed',OLLAMA_BASE_URL='http://example.com:11434'),patch('axiom.ollama.requests.post') as post:
            with self.assertRaises(ValueError):complete([])
            post.assert_not_called()
        reply=MagicMock();reply.json.return_value={'message':{'content':'Fixture response'},'model':'already-installed'}
        with patch.dict(os.environ,OLLAMA_ENABLED='true',OLLAMA_MODEL='already-installed',OLLAMA_BASE_URL='http://127.0.0.1:11434'),patch('axiom.ollama.requests.post',return_value=reply) as post:
            self.assertEqual(complete([])[0],'Fixture response')
            self.assertEqual(post.call_args.kwargs['json']['options']['num_gpu'],0)
            self.assertEqual(post.call_args.kwargs['json']['keep_alive'],0)

    def test_arithmetic_rejects_executable_expressions(self):
        self.assertIsNone(calculate('__import__("os").system("id")'))
        self.assertIsNone(calculate('2 ** 1000000'))

    def test_conversation_operations_and_idempotent_turns(self):
        with patch.dict(os.environ,ALLOW_EXTERNAL_INFERENCE='false',GENERATION_FREE_VERIFIED='false',OLLAMA_ENABLED='false'),patch('axiom.session_search.encoder',return_value=None),self.client() as c:
            c.get('/api/health')
            d=c.post('/api/documents',files={'file':('guide.txt',b'Verification checks specified requirements. Validation checks intended use.')},data={'profile':'High'}).json()
            def ask(text,chat='history',turn=''):
                return c.post('/api/chat',json={'text':text,'conversation':chat,'scope':d['document_id'],'turn_id':turn}).json()[-1]
            first=ask('Explain verification.',turn='stable-turn')
            duplicate=ask('Explain verification.',turn='stable-turn')
            self.assertEqual(first['id'],duplicate['id'])
            self.assertEqual(len(c.get('/api/conversations/history').json()),2)
            cited=ask('Where exactly did you find that information?')
            self.assertEqual(cited['trace']['intent'],'previous_answer_citations')
            self.assertIn('guide.txt',cited['text']);self.assertEqual(cited['sources'][0]['id'],first['sources'][0]['id'])
            simple=ask('Explain that more simply')
            self.assertEqual(simple['trace']['intent'],'previous_answer_simplification')
            self.assertTrue(simple['sources'])
            recap=ask('Summarize everything we discussed')
            self.assertEqual(recap['trace']['intent'],'conversation_summary');self.assertIn('[S',recap['text'])
            unrelated=ask('Summarize everything we discussed','different')
            self.assertEqual(unrelated['trace']['status'],'clarification')

    def test_fallback_reasons_are_distinct(self):
        from axiom.routing import generation_reason
        with patch.dict(os.environ,ALLOW_EXTERNAL_INFERENCE='false'):
            self.assertEqual(generation_reason({})[0],'external_inference_disabled')
        for error,code in [('http_429','provider_rate_limit'),('ConnectionError','network_failure'),('http_404','model_unavailable'),('http_401','credentials_rejected')]:
            self.assertEqual(generation_reason({'attempts':[{'error':error}]})[0],code)
        with patch.dict(os.environ,ALLOW_EXTERNAL_INFERENCE='true',GENERATION_FREE_VERIFIED='true',ALLOW_GROQ='false',ALLOW_GEMINI='false',ALLOW_OPENROUTER='false'):
            self.assertEqual(generation_reason({})[0],'credentials_missing')

    def test_supported_evidence_survives_provider_refusal(self):
        from axiom.generate import REFUSAL
        def refused(*args,**kwargs):
            if False:yield {}
            return REFUSAL,{'actual_provider':'fixture','actual_model':'fixture','attempts':[{'status':'completed'}]}
        with patch.dict(os.environ,ALLOW_EXTERNAL_INFERENCE='true',GENERATION_FREE_VERIFIED='true',OLLAMA_ENABLED='false'),patch('axiom.routing.provider_ready',return_value=True),patch('axiom.session_search.encoder',return_value=None),patch('axiom.intelligence.generate_events',refused),self.client() as c:
            c.get('/api/health')
            c.post('/api/documents',files={'file':('verified.txt',b'The verification code is ORION-74.')},data={'profile':'High'})
            a=c.post('/api/chat',json={'text':'What is the verification code?','conversation':'support'}).json()[-1]
            self.assertEqual(a['trace']['status'],'answered')
            self.assertEqual(a['trace']['answer_kind'],'extractive_fallback')
            self.assertIn('ORION-74',a['text']);self.assertIn('[S',a['text'])

    def test_runtime_cleanup_removes_session_history(self):
        with patch('axiom.session_search.encoder',return_value=None),self.client() as c:
            c.get('/api/health')
            runtime=app.state.workspaces.runtime.path
            self.assertTrue(runtime.exists())
        self.assertFalse(runtime.exists())
