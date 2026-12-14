import unittest

from axiom.live_voice import remove_operation_command


class VoiceCommandTests(unittest.TestCase):
    def test_supported_operation_phrases_are_removed(self):
        for phrase in ("start operation", "start your operation", "start your RAG operation"):
            with self.subTest(phrase=phrase):
                self.assertEqual(remove_operation_command("Explain NASA. " + phrase),
                                 ("Explain NASA", True))

    def test_command_is_case_insensitive_and_requires_ending(self):
        self.assertEqual(remove_operation_command("Explain this. START YOUR RAG OPERATION!"),
                         ("Explain this", True))
        self.assertEqual(remove_operation_command("start operation tomorrow"),
                         ("start operation tomorrow", False))


if __name__ == "__main__":
    unittest.main()
