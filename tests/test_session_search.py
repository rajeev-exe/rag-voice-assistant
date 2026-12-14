"""Check local hybrid top hits against the previous lexical baseline on isolated data."""
import tempfile
import unittest

from axiom.core import BM25
from axiom.session_search import SessionSearch
from axiom.store import Store


class SessionSearchTest(unittest.TestCase):
    def test_known_sources_scope_and_deletion(self):
        with tempfile.TemporaryDirectory() as path:
            library=Store(path)
            cases=[("Precision.txt","Calibration requires a quartz oscillator.","quartz oscillator"),
                   ("Access.txt","Visitor passes expire at midnight.","visitor passes"),
                   ("Finance.txt","Purchase receipts require a ledger identifier.","ledger identifier")]
            docs=[library.add(name,text.encode()) for name,text,_ in cases]
            search=SessionSearch(library)
            chunks=library.chunks()
            baseline=BM25(chunks)
            for name,_,query in cases:
                self.assertEqual(chunks[baseline.search(query,1)[0][0]].source,name)
                self.assertEqual(search.search(query,"")[0][0][0].source,name)
            scoped,_=search.search("visitor passes",docs[0]["id"])
            self.assertTrue(all(c.source=="Precision.txt" for c,_ in scoped))
            library.remove(docs[0]["id"])
            self.assertFalse(search.search("quartz oscillator",docs[0]["id"])[0])
