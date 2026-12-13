import unittest
from axiom.core import Chunk, Retriever
from eval.compare import evaluate

class EvaluationTests(unittest.TestCase):
    def test_page_rank_metrics_and_refusal_exclusion(self):
        retriever = Retriever([Chunk('1','a.pdf',3,'alpha'), Chunk('2','a.pdf',4,'beta')])
        cases = [dict(id='a', question='alpha', source='a.pdf', pages=[3], split='development', refusal_expected=False),
                 dict(id='b', question='unanswerable', source=None, pages=[], split='held_out', refusal_expected=True)]
        result = evaluate(retriever, cases, 'bm25')
        self.assertEqual(result['sample_count'], 1)
        self.assertEqual(result['page_hit_at_1'], 1.0)
        self.assertEqual(result['mrr_at_5'], 1.0)
