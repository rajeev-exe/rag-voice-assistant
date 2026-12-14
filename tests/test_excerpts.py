import tempfile
import unittest
from unittest.mock import patch

from axiom.excerpts import excerpts
from axiom.routing import fallback_reason
from axiom.store import Store


class ExcerptTests(unittest.TestCase):
    def test_removes_nasa_running_header_and_preserves_numbers(self):
        passage = "24 3.0 NASA Program/Project Life Cycle NASA SYSTEMS ENGINEERING HANDBOOK The architec- ture has 12 units. Ask someone else."
        self.assertEqual(excerpts("architecture", passage), ["The architecture has 12 units."])

    def test_removes_generic_page_footer_and_joins_hyphen_break(self):
        passage = "The sys-\ntems engineer owns the plan. Confidential · Page 12"
        self.assertEqual(excerpts("systems engineer", passage), ["The systems engineer owns the plan."])

    def test_unrelated_passage_hidden(self):
        self.assertEqual(excerpts("Breakfast hours?", "The submarine has a radio."), [])

    def test_sentence_limit_and_order(self):
        passage = "Launch begins Monday. Launch review follows. Review votes count. Launch concludes."
        self.assertEqual(excerpts("Launch review", passage), [
            "Launch begins Monday.", "Launch review follows."])

    @patch.dict("os.environ", {"ALLOW_EXTERNAL_INFERENCE":"false"}, clear=True)
    def test_global_authorization_banner(self):
        self.assertIn("disabled", fallback_reason({"attempts":[]}))

    def test_evaluation_pdf_denied(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError, "Evaluation materials"):
                Store(directory).add("RAG_Test_Sheet_DO_NOT_UPLOAD.pdf", b"%PDF")

    def test_different_numeric_claims_from_distinct_sources(self):
        from axiom.excerpts import numeric_disagreements
        rows=[("a",1,"Breakfast starts at 7 AM.",0),("b",2,"Breakfast starts at 9 AM.",0)]
        self.assertEqual(numeric_disagreements("Breakfast",rows),[(1,rows[0][2],2,rows[1][2])])
