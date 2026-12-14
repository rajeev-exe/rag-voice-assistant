import json
import unittest
from unittest.mock import patch

from axiom.dictation import cloud_setup, dictation_hints, parse_cloud_message
from axiom.config import cloud_authorized
from axiom.core import Chunk


class DictationTests(unittest.TestCase):
    def test_hints_include_file_names_and_key_terms(self):
        hints = dictation_hints(
            [{"name": "resume.pdf"}],
            [Chunk("1", "resume.pdf", 1, "Python Python Kubernetes resume")],
        )
        self.assertIn("resume.pdf", hints)
        self.assertIn("python", hints)
        self.assertIn("kubernetes", hints)

    def test_cloud_setup_uses_live_transcription_and_vocabulary(self):
        setup = cloud_setup(["resume.pdf", "Python"])
        audio = setup["setup"]["inputAudioTranscription"]
        self.assertEqual(setup["setup"]["model"], "models/gemini-transcribe-live-1")
        self.assertEqual(audio["customVocabulary"], ["resume.pdf", "Python"])
        self.assertEqual(audio["mode"], "VERBATIM")

    def test_cloud_messages_parse_interim_final_and_rate_limit(self):
        interim = {"serverContent": {"interimInputTranscription": {"text": "What skills"}}}
        final = {"serverContent": {"inputTranscription": {"text": "What skills are listed?"}}}
        rate = {"error": {"code": 429, "message": "Quota reached"}}
        self.assertEqual(parse_cloud_message(json.dumps(interim)), {"type": "interim", "text": "What skills"})
        self.assertEqual(parse_cloud_message(json.dumps(final)), {"type": "final", "text": "What skills are listed?"})
        self.assertEqual(parse_cloud_message(json.dumps(rate)), {"type": "error", "message": "Rate limit reached. Try again later."})

    def test_cloud_authorization_requires_both_settings(self):
        with patch.dict("os.environ", {
            "ALLOW_EXTERNAL_INFERENCE": "true",
            "ALLOW_GEMINI_LIVE": "true",
        }, clear=True):
            self.assertTrue(cloud_authorized())
        with patch.dict("os.environ", {
            "ALLOW_EXTERNAL_INFERENCE": "true",
            "ALLOW_GEMINI_LIVE": "false",
        }, clear=True):
            self.assertFalse(cloud_authorized())


if __name__ == "__main__":
    unittest.main()
