import json
import unittest
from unittest.mock import Mock, patch

from axiom.core import Chunk, Retriever
from axiom.voice_grounding import search_documents
from axiom.voice_protocol import parse_voice_message, voice_setup


class VoiceLiveTests(unittest.TestCase):
    def test_voice_setup_uses_live_model_tool_and_audio(self):
        setup = voice_setup("gemini-4-live", ["resume.pdf", "Python"])
        config = setup["setup"]
        self.assertEqual(config["model"], "models/gemini-4-live")
        self.assertEqual(config["generationConfig"]["responseModalities"], ["AUDIO"])
        declaration = config["tools"][0]["functionDeclarations"][0]
        self.assertEqual(declaration["name"], "search_documents")
        self.assertEqual(config["inputAudioTranscription"]["customVocabulary"], ["resume.pdf", "Python"])

    def test_voice_messages_parse_captions_audio_and_tool_call(self):
        message = {
            "serverContent": {
                "inputTranscription": {"text": "What are my skills?"},
                "outputTranscription": {"text": "Your resume lists Python."},
                "modelTurn": {"parts": [{"inlineData": {"data": "AAAA"}}]},
            },
            "toolCall": {"functionCalls": [{"name": "search_documents", "id": "1", "args": {"query": "skills"}}]},
        }
        events = parse_voice_message(json.dumps(message))
        self.assertIn({"type": "caption", "role": "user", "text": "What are my skills?"}, events)
        self.assertIn({"type": "caption", "role": "assistant", "text": "Your resume lists Python."}, events)
        self.assertIn({"type": "audio", "data": "AAAA"}, events)
        self.assertEqual(events[-1]["calls"][0]["name"], "search_documents")

    def test_empty_setup_complete_is_recognized(self):
        self.assertEqual(parse_voice_message(json.dumps({"setupComplete": {}})), [{"type": "setup_complete"}])

    def test_search_documents_uses_existing_retriever(self):
        chunks = [Chunk("1", "resume.txt", 1, "Python and SQL skills.")]
        store = Mock(chunks=lambda: chunks, version=lambda: 1)
        with patch("axiom.voice_grounding.Store", return_value=store), \
             patch("axiom.voice_grounding._retriever", return_value=Retriever(chunks)):
            result = search_documents("skills")
        self.assertEqual(result["results"][0]["source"], "resume.txt")
        self.assertIn("Python", result["results"][0]["text"])


if __name__ == "__main__":
    unittest.main()
