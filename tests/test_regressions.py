import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from axiom.core import Chunk, Retriever
from axiom.store import Store

class RegressionTests(unittest.TestCase):
    def test_conflicting_documents_are_both_retrievable(self):
        chunks=[Chunk('a:1:0','a.txt',1,'Breakfast is free.'), Chunk('b:1:0','b.txt',1,'Breakfast costs ten.')]
        hits=Retriever(chunks).search('breakfast',k=5)
        self.assertEqual({chunk.source for chunk,_ in hits},{'a.txt','b.txt'})
        # Retrieval alone does not identify or resolve contradictions.
    def test_scope_before_top_k(self):
        chunks = [Chunk('aaaaaaaaaaaaaaaa:1:0','a',1,'alpha') for _ in range(20)]
        chunks += [Chunk('bbbbbbbbbbbbbbbb:1:0','b',1,'alpha beta')]
        hits = Retriever(chunks).search('alpha', k=1, document_ids=['bbbbbbbbbbbbbbbb'])
        self.assertEqual([c.source for c, _ in hits], ['b'])
        self.assertEqual(Retriever(chunks).search('alpha', document_ids=[]), [])

    def test_interrupted_snapshot_replace_preserves_old_state(self):
        with tempfile.TemporaryDirectory() as d:
            store = Store(d)
            first = store.add('a.txt', b'alpha', 'A')
            with patch('axiom.store.os.replace', side_effect=OSError('interrupted')):
                with self.assertRaises(OSError): store.add('b.txt', b'beta', 'B')
            docs, chunks = Store(d).snapshot()
            self.assertEqual([x['id'] for x in docs], [first['id']])
            self.assertEqual([x.text for x in chunks], ['alpha'])
            self.assertFalse(list(Path(d).glob('.snapshot-*')))

    def test_delete_only_target_and_invalidate(self):
        with tempfile.TemporaryDirectory() as d:
            store = Store(d)
            first = store.add('a.txt', b'alpha')
            store.add('b.txt', b'beta')
            (Path(d) / 'vectors.npy').write_bytes(b'old')
            store.remove(first['id'])
            self.assertEqual([x.text for x in store.chunks()], ['beta'])
            self.assertFalse((Path(d) / 'vectors.npy').exists())

if __name__ == '__main__': unittest.main()
