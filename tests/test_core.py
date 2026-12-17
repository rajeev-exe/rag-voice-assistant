import unittest
import tempfile
from pathlib import Path
from axiom.core import Chunk, BM25, chunk_text, fuse, Retriever, ingest, save_chunks, load_chunks, select_evidence
from axiom.generate import generate, REFUSAL

class CoreTests(unittest.TestCase):
    def setUp(self):
        self.chunks = [Chunk("1", "a.pdf", 4, "verification checks technical requirements"), Chunk("2", "b.pdf", 8, "validation checks stakeholder expectations")]
    def test_chunk_overlap(self):
        self.assertEqual(list(chunk_text("a b c d e f", 4, 2)), ["a b c d", "c d e f"])
    def test_no_empty_chunks(self):
        self.assertEqual(list(chunk_text(" ")), [])
    def test_bm25(self):
        self.assertEqual(BM25(self.chunks).search("verification")[0][0], 0)
    def test_rank_fusion(self):
        self.assertEqual(fuse([(0, 1), (1, 0.8)], [(1, 1), (2, 0.9)])[0][0], 1)
    def test_no_evidence(self):
        self.assertEqual(generate("x", [], provider="search"), REFUSAL)
    def test_empty_query(self):
        self.assertEqual(Retriever(self.chunks).search("  "), [])

    def test_small_library_uses_full_text_without_score_filter(self):
        corpus = [
            Chunk("1", "resume.txt", 1, "Cyber Security Intern"),
            Chunk("2", "resume.txt", 1, "Python, Java and SQL"),
            Chunk("3", "resume.txt", 1, "Education: Computer Science"),
        ]
        selected = select_evidence(corpus, [(corpus[0], 0.1)])
        self.assertEqual([chunk.id for chunk, _ in selected], ["1", "2", "3"])

    def test_large_library_keeps_best_retrieved_passages(self):
        corpus = [Chunk(str(i), "book.txt", 1, "x" * 100) for i in range(3)]
        candidates = [(corpus[2], 0.9), (corpus[1], 0.8)]
        self.assertEqual(select_evidence(corpus, candidates, maximum_chars=10), candidates)

    def test_text_ingestion_metadata_and_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "policy.txt"
            source.write_text(" ".join(f"word{i}" for i in range(200)), encoding="utf-8")
            chunks = ingest(source)
            self.assertEqual(len(chunks), 1)
            self.assertTrue(all(c.source == "policy.txt" and c.page == 1 for c in chunks))
            self.assertEqual(chunks[0].text, source.read_text())
            self.assertEqual((chunks[0].metadata['char_start'], chunks[0].metadata['char_end']), (0, len(source.read_text())))
            index = Path(directory) / "chunks.json"
            save_chunks(chunks, index)
            self.assertEqual(load_chunks(index), chunks)

    def test_blank_pdf_produces_no_chunks(self):
        from pypdf import PdfWriter
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "blank.pdf"
            writer = PdfWriter()
            writer.add_blank_page(width=72, height=72)
            writer.write(source)
            self.assertEqual(ingest(source), [])

if __name__ == "__main__":
    unittest.main()
