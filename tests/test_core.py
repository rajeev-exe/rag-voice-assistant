import unittest
import tempfile
from pathlib import Path
from axiom.core import Chunk, BM25, chunk_text, fuse, Retriever, ingest, save_chunks, load_chunks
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

    def test_text_ingestion_metadata_and_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "policy.txt"
            source.write_text(" ".join(f"word{i}" for i in range(200)), encoding="utf-8")
            chunks = ingest(source)
            self.assertEqual(len(chunks), 2)
            self.assertTrue(all(c.source == "policy.txt" and c.page == 1 for c in chunks))
            self.assertNotEqual(chunks[0].id, chunks[1].id)
            self.assertEqual(chunks[0].text.split()[-35:], chunks[1].text.split()[:35])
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
