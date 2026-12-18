import json
import os
import sqlite3
import tempfile
import unittest
from zipfile import ZipFile
from io import BytesIO
from contextlib import closing
from unittest.mock import patch
from fastapi.testclient import TestClient
from axiom.core import Chunk, Retriever
from axiom.failures import diagnose
from axiom.intelligence import Options, intelligence, rewrite, support, enough, normalize_question
from axiom.platform_api import app
from axiom.dictation import cloud_setup
from axiom.store import Store
from axiom.structured import graph, readonly, table
from eval.lab import metrics


class WorkspaceTests(unittest.TestCase):
    def test_two_browser_owners_and_voice(self):
        with patch.dict(os.environ,ALLOW_EXTERNAL_INFERENCE="false"), TestClient(app,base_url="http://localhost") as client:
            client.get("/api/health")
            doc=client.post("/api/documents",files={"file":("memo.txt",b"Orchid allocation is 93.")},data={"profile":"Medium"}).json()
            q={"conversation":"a","text":"What is the Orchid allocation?"}
            answer=client.post("/api/chat",json=q).json()[1]
            self.assertIn("93",answer["text"])
            self.assertEqual(client.get("/api/conversations/a").json()[-1]["trace"]["context"],answer["trace"]["context"])
            self.assertEqual(client.put("/api/messages/"+answer["id"]+"/feedback",json=-1).status_code,200)
            exported=client.get("/api/failures/export").json()
            self.assertEqual(len(exported),1)
            self.assertIn(exported[0]["stage"],{"unconfirmed","possible insufficient evidence","retrieval","rank fusion","context assembly","potential generation failure","answer construction","labelled evidence retained"})
            client.cookies.clear()
            self.assertEqual(client.get("/api/documents").status_code,401)
            client.get("/api/health")
            self.assertEqual(client.get("/api/conversations/a").status_code,404)
            self.assertEqual(client.post("/api/messages/"+answer["id"]+"/diagnose",json={}).status_code,404)
            self.assertEqual(client.get("/api/chunks",params={"document":doc["document_id"]}).json(),[])
            self.assertEqual(client.delete("/api/documents/"+doc["id"]).status_code,404)
            for voice in (True,False):
                result=client.post("/api/chat",json={**q,"voice":voice,"owner_id":doc["owner_id"]}).json()[1]
                self.assertEqual(result["trace"]["intent"],"general_knowledge")
                self.assertIn("Enable General AI",result["text"])
                self.assertFalse(result["sources"])
                self.assertNotIn("93",result["text"])

    def test_version_and_failed_preparation(self):
        with tempfile.TemporaryDirectory() as d:
            store=Store(d,identity={"session_id":"session"})
            one=store.add("a.txt",b"original")
            self.assertEqual(store.add("a.txt",b"original"),one)
            def failure(chunks,progress):raise ValueError("embedding unavailable")
            with self.assertRaises(ValueError):store.add("a.txt",b"updated",prepare=failure)
            self.assertEqual(store.chunks()[0].text,"original")
            two=store.add("a.txt",b"updated")
            self.assertEqual(two["document_id"],one["document_id"])
            self.assertEqual(two["version"],2)
            self.assertEqual([c.text for c in store.chunks()],["updated"])


class EngineeringTests(unittest.TestCase):
    def test_office_text_and_paragraphs(self):
        for suffix,part,body in [
                ("docx","word/document.xml","<document><p><r><t>Orchid maintenance</t></r></p></document>"),
                ("pptx","ppt/slides/slide1.xml","<slide><p><r><t>Orchid maintenance</t></r></p></slide>")]:
            with self.subTest(suffix=suffix),tempfile.TemporaryDirectory() as root:
                data=BytesIO()
                with ZipFile(data,"w") as archive:archive.writestr(part,body)
                store=Store(root)
                store.add("notes."+suffix,data.getvalue())
                self.assertEqual(store.chunks()[0].text,"Orchid maintenance")

    def test_experimental_route_and_conflict_subject(self):
        corpus=[Chunk(str(i),str(i)+".txt",1,t) for i,t in enumerate((
            "Employees receive 12 sick days.","Employees receive 15 sick days.","Managers receive 18 sick days."))]
        def retrieve(q,trace,opts):return Retriever(corpus).search(q,diagnostics=trace),"bm25"
        gen=intelligence("What about managers?","How many sick days do employees receive?",corpus,retrieve,Options())
        with self.assertRaises(StopIteration) as stop:
            while True:next(gen)
        self.assertIn("18",stop.exception.value[0])
        self.assertNotIn("12",stop.exception.value[0])

    def test_metrics(self):
        r=metrics(["b","b","a"],{"a":2,"c":1},2)
        self.assertEqual((r["mrr"],r["precision"],r["recall"]),(.5,.5,.5))
        self.assertLess(r["ndcg"],1)

    def test_stage_diagnosis(self):
        trace=dict(attempts=[],retrieved=["a"],context=[],llm_context=[])
        self.assertEqual(diagnose(trace,"x",relevant=["a"])["stage"],"context assembly")
        self.assertEqual(diagnose(trace,"x")["verification"],"unconfirmed")

    def test_preserve_identifier_and_negation(self):
        q="Which employees cannot approve IAM-2026?"
        self.assertEqual(rewrite("What about managers?",q)[0],"Which managers cannot approve IAM-2026?")
        self.assertTrue(rewrite("Compare both","")[1])

    def test_sql_and_graph(self):
        with tempfile.TemporaryDirectory() as d:
            s=Store(d)
            s.add("stock.csv",b"depot,crates\neast,12\nwest,10\n")
            self.assertIn("22",table("Total crates",s.chunks())[0])
            self.assertIn("12",table("Sum crates where depot equals east",s.chunks())[0])
            self.assertIsNone(table("drop table facts",s.chunks()))
        with closing(sqlite3.connect(":memory:")) as con:
            readonly(con)
            with self.assertRaises(sqlite3.DatabaseError):con.execute("CREATE TABLE a(i)")
        edges=[Chunk("1","a",1,"Mira owns Atlas."),Chunk("2","b",1,"Atlas supplies probes.")]
        self.assertEqual(len(graph("Who owns the company that supplies probes?",edges)[1]),2)

    def test_hosted_transcription_prefers_english(self):
        setup=cloud_setup(["Rajeev Gandhi","Python"])
        language_codes=setup["setup"]["inputAudioTranscription"]["languageCodes"]
        self.assertIn("en-US",language_codes)

    def test_short_name_profile_and_vague_followups(self):
        hits=[(Chunk("resume","Resume_FEB.pdf",1,"Rajeev Gandhi is a Computer Science undergraduate skilled in Python, Java and SQL."),0.)]
        self.assertTrue(enough("Rajeev Gandhi",hits))
        self.assertTrue(enough("what are his technical skills",hits))
        rewritten,clarification=rewrite("rajeev gandhi","")
        self.assertEqual(rewritten,"Who is Rajeev Gandhi?")
        rewritten,clarification=rewrite("how is rajeev","")
        self.assertIn("professional profile",clarification)
        rewritten,clarification=rewrite("what are his projects","Who is Rajeev Gandhi?")
        self.assertIn("Rajeev Gandhi",rewritten)

    def test_profile_evidence_cannot_identify_another_person(self):
        hits=[(Chunk("profile","profile.txt",1,"Mira Shah is a software engineer with Python skills."),1.)]
        self.assertFalse(enough("Who is Arjun Patel?",hits))

    def test_document_subject_uses_sole_document_opening(self):
        chunks=[Chunk("a","profile.txt",1,"Mira Shah is a software engineer."),
                Chunk("b","profile.txt",1,"She built a planning tool.")]
        index=Retriever(chunks)
        def search(q,trace,opts):return index.search(q,"bm25",opts.k,diagnostics=trace),"bm25"
        gen=intelligence("Who is this document about?","",chunks,search,Options())
        with self.assertRaises(StopIteration) as stop:
            while True:next(gen)
        answer,_,trace=stop.exception.value
        self.assertIn("Mira Shah",answer)
        self.assertEqual(trace["status"],"answered")

    def test_document_derived_name_variants_and_document_typo(self):
        corpus=[Chunk("profile","profile.txt",1,"Mira Shah is a software engineer. She has Python skills.")]
        self.assertEqual(normalize_question("Tell about Mir.",corpus)[0],"Who is Mira Shah?")
        self.assertIn("Do you mean Mira Shah",normalize_question("Tell about Myra Shah.",corpus)[1])
        self.assertEqual(normalize_question("tell about the dpcument you have",corpus)[0],"Summarize the document.")
        resume=[Chunk("resume","resume.txt",1,"Rajeev Gandhi is a Computer Science undergraduate. He has Python skills.")]
        self.assertIn("Do you mean Rajeev Gandhi",normalize_question("Rajiv Gandhi",resume)[1])
        self.assertEqual(normalize_question("Rajeev Gandhi's profile",resume)[0],"Who is Rajeev Gandhi?")
        self.assertIn("Do you mean Rajeev Gandhi",normalize_question("Who is Rajiv Gandhi?",resume)[1])

    def test_ingest_emits_real_chunk_created_events(self):
        from axiom.core import ingest
        page = "Rajeev Gandhi is a Computer Science undergraduate. He has Python skills."
        events=[]
        with tempfile.TemporaryDirectory() as root:
            path=os.path.join(root,"resume.txt")
            open(path,"w",encoding="utf-8").write(page)
            ingest(path,size=12,overlap=2,on_progress=events.append)
        chunk_events=[event for event in events if event["stage"]=="chunk_created"]
        self.assertTrue(chunk_events)
        ids=[event["chunk"]["chunk_id"] for event in chunk_events]
        self.assertEqual(len(ids),len(set(ids)))
        for event in chunk_events:
            chunk=event["chunk"]
            self.assertTrue(chunk["text"])
            self.assertEqual(chunk["token_count"],len(chunk["text"].split()))

    def test_structured_pdf_spans_keep_sentences_and_offsets(self):
        from axiom.core import ingest
        page = "Mira Shah is an engineer. She uses Python. Her project is Atlas."
        with tempfile.TemporaryDirectory() as root:
            path = os.path.join(root,"resume.pdf")
            with open(path,"wb") as handle:handle.write(b"synthetic fixture")
            with patch("axiom.parsing.pages",return_value=(3,iter([[('paragraph',page)]]*3))):
                chunks=ingest(path,size=7,overlap=2)
        self.assertEqual({c.page for c in chunks},{1,2,3})
        self.assertTrue(chunks)
        self.assertEqual(len({c.id for c in chunks}),len(chunks))
        for c in chunks:
            self.assertTrue(c.text.strip())
            self.assertEqual(page[c.metadata['char_start']:c.metadata['char_end']],c.text)
            self.assertTrue(c.text.endswith('.'))

    def test_claim_checks(self):
        hits=[(Chunk("a","A",1,"The allowance is 12 days."),0.)]
        self.assertEqual(support("The allowance is 13 days. [S1]",hits),"failed")
        self.assertEqual(support("The allowance is 12 days. [S1]",hits),"passed")
