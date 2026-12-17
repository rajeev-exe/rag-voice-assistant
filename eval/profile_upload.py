"""Local, isolated CPU profile of the document processing stages.

Usage: .venv/bin/python -m eval.profile_upload /path/to/document.pdf
No document text or credentials are printed or sent to a provider.
"""
import argparse
import resource
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from axiom.core import Dense, Retriever, structured_spans
from axiom.parsing import pdf_blocks
from axiom.session_search import encoder


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("document", type=Path)
    parser.add_argument("--prewarm", action="store_true", help="Load the model before timing upload stages")
    args = parser.parse_args()
    path = args.document
    if args.prewarm:
        encoder()
    timings = {}
    peaks = {}

    def measure(stage, action):
        start = perf_counter()
        result = action()
        timings[stage] = round((perf_counter() - start) * 1000, 2)
        peaks[stage] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1)
        return result

    data = measure("file read", path.read_bytes)
    with TemporaryDirectory() as root:
        copy = Path(root) / path.name
        measure("file save", lambda: copy.write_bytes(data))
        from pypdf import PdfReader
        reader = PdfReader(copy)
        total = len(reader.pages)
        extracted = measure("PDF extraction", lambda: [(page.extract_text() or "") for page in reader.pages])
    cleaned = measure("clean/sections", lambda: [(i, text, offset) for i, raw in enumerate(extracted, 1)
                         for kind, text, offset in pdf_blocks(raw) if kind == "paragraph" and text.strip()])
    from axiom.core import Chunk
    chunks = measure("chunking", lambda: [Chunk(f"{page}:{offset}:{i}", path.name, page, text[a:b])
                      for page, text, offset in cleaned for i, (a,b) in enumerate(structured_spans(text, 220, 35))])
    model = measure("model load", encoder)
    if model is None:
        raise RuntimeError("BGE model unavailable")
    dense = measure("embedding", lambda: Dense(chunks, model=model))
    measure("BM25/index", lambda: Retriever(chunks, dense))
    total_ms = sum(timings.values())
    print(f"pages={total} chunks={len(chunks)} total_ms={total_ms:.2f}")
    for stage, ms in timings.items():
        print(f"{stage:16} {ms:10.2f} ms {100*ms/total_ms:6.1f}% peak_MiB={peaks[stage]}")


if __name__ == "__main__":
    main()
