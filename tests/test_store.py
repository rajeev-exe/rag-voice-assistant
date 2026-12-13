import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock
from axiom.store import Store
from axiom.core import Chunk, Retriever, normalize, fuse
from axiom.generate import generate, REFUSAL

class StoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Store(self.tmp.name)
    def tearDown(self): self.tmp.cleanup()
    def test_add_persist_duplicate_remove(self):
        doc = self.store.add('../sample.md', b'alpha beta gamma', 'NASA')
        self.assertEqual(doc['name'], 'sample.md')
        self.assertEqual(Store(self.tmp.name).chunks()[0].text, 'alpha beta gamma')
        with self.assertRaisesRegex(ValueError, 'already indexed'):
            self.store.add('other.md', b'alpha beta gamma')
        self.store.remove(doc['id'])
        self.assertEqual(self.store.chunks(), [])
    def test_bad_input(self):
        for name, data in [('a.exe', b'abc'), ('a.txt', b''), ('a.pdf', b'not a pdf')]:
            with self.subTest(name=name), self.assertRaises(Exception): self.store.add(name, data)
        with self.assertRaises(ValueError): self.store.add('a.txt', b'abc', size=5, overlap=5)
    def test_change_invalidates_vectors(self):
        (Path(self.tmp.name)/'vectors.npy').write_bytes(b'old')
        self.store.add('a.txt', b'abc')
        self.assertFalse((Path(self.tmp.name)/'vectors.npy').exists())
    def test_empty_index(self):
        self.assertEqual(Retriever([]).search('question'), [])
    def test_normalize_and_fusion(self):
        import numpy as np
        self.assertAlmostEqual(float(normalize([3,4]) @ normalize([3,4])), 1.0)
        self.assertEqual(fuse([(0,9),(1,8)], [(1,9)])[0][0], 1)
    @patch('axiom.generate.requests.post')
    def test_citation_validation(self, post):
        hits = [(Chunk('1','a.txt',1,'evidence'), 1)]
        post.return_value = Mock(status_code=200, json=lambda: {'choices':[{'message':{'content':'Answer [S2]'}}]})
        self.assertEqual(generate('q', hits, 'groq', api_key='test'), REFUSAL)
        post.return_value.json = lambda: {'choices':[{'message':{'content':'Answer [S1]'}}]}
        self.assertEqual(generate('q', hits, 'groq', api_key='test'), 'Answer [S1]')
    @patch('axiom.generate.requests.post')
    def test_rate_limit(self, post):
        post.return_value = Mock(status_code=429)
        with self.assertRaises(RuntimeError): generate('q', [(Chunk('1','a',1,'x'),1)], 'groq', api_key='test')

if __name__ == '__main__': unittest.main()
