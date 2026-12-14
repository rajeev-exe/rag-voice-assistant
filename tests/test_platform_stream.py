import os
import unittest
from unittest.mock import MagicMock, patch

from axiom.core import Chunk
from axiom.generate import REFUSAL
from axiom.routing import generate_events


class StreamTests(unittest.TestCase):
    def test_invalid_citation_replaces_provisional_tokens(self):
        response = MagicMock()
        response.iter_lines.return_value = [
            b'data: {"model":"fixture","choices":[{"delta":{"content":"Result "}}]}',
            b'data: {"choices":[{"delta":{"content":"[S3]"}}]}',
            b'data: [DONE]']
        with patch.dict(os.environ, {"ALLOW_EXTERNAL_INFERENCE":"true","ALLOW_GROQ":"true",
                "GROQ_API_KEY":"fixture","GROQ_MODEL":"openai/gpt-oss-20b"}, clear=True), patch(
                "axiom.routing.requests.post",return_value=response):
            stream = generate_events("Inspection?", [(Chunk("id","procedure.txt",1,"Inspection is required."),1)])
            self.assertEqual(next(stream), {"delta":"Result "})
            self.assertEqual(next(stream), {"delta":"[S3]"})
            with self.assertRaises(StopIteration) as stop:
                next(stream)
            result, trace = stop.exception.value
            self.assertEqual(result, REFUSAL)
            self.assertEqual(trace["actual_model"], "fixture")
