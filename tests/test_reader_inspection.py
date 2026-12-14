import re
import unittest
from pathlib import Path
from axiom.core import Chunk
from axiom.inspection import shared_boundary, chunk_length_histogram
from axiom.reader import FILES, ROOT, read_document

class ReaderTests(unittest.TestCase):
    def test_allowlist_and_links(self):
        self.assertEqual(len(FILES),18)
        for name in FILES:
            content=read_document(name)
            for link in re.findall(r'\]\(([^)]+)\)',content):
                if not link.startswith(('http://','https://','#')):
                    self.assertTrue((ROOT/link.split('#')[0]).exists(), f'{name}: {link}')
        with self.assertRaises(ValueError): read_document('../.env')
    def test_overlap_and_histogram(self):
        self.assertEqual(shared_boundary('one two three','two three four'),('two three','four'))
        self.assertEqual(shared_boundary('a','b'),('', 'b'))
        chunks=[Chunk('1','a',1,'one two'),Chunk('2','a',1,'one')]
        self.assertEqual(chunk_length_histogram(chunks,2),{'0–1':1,'2–3':1})
