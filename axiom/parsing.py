"""Bounded local parsers. A block is a heading, paragraph, or complete table row."""
import csv
import io
import re
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

FORMATS = {".pdf", ".txt", ".md", ".csv", ".docx", ".pptx", ".png", ".jpg", ".jpeg"}


def pdf_blocks(text):
    """Keep PDF page offsets while separating short visible section headings."""
    blocks = []
    start = 0
    position = 0
    for line in text.splitlines(keepends=True):
        stripped = line.strip()
        heading = (4 <= len(stripped) <= 100 and
                   (stripped.isupper() or
                    (len(stripped) <= 60 and stripped.istitle() and not re.search(r"[.!?:]", stripped)) or
                    bool(re.match(r"^\d+(?:\.\d+)*\s+[A-Z][^.!?]{2,}$", stripped))))
        if heading:
            if text[start:position].strip():
                blocks.append(("paragraph", text[start:position], start))
            blocks.append(("heading", stripped, position))
            start = position + len(line)
        position += len(line)
    if text[start:].strip():
        blocks.append(("paragraph", text[start:], start))
    return blocks


def table_blocks(rows):
    header = next(rows, [])
    if not header or any(not h.strip() for h in header) or len(set(header)) != len(header):
        raise ValueError("Tables need distinct, non-empty column headings")
    for row in rows:
        if not row:
            continue
        if len(row) != len(header):
            raise ValueError("Row width differs from the column headings")
        yield "row", dict(zip(header,row))


def office_pages(path):
    def local(el):
        return el.tag.rsplit("}", 1)[-1]

    def text(el):
        return " ".join(t.text or "" for t in el.iter() if local(t) == "t").strip()

    with zipfile.ZipFile(path) as archive:
        if sum(i.file_size for i in archive.infolist()) > 64 * 1024**2:
            raise ValueError("Office document exceeds expanded size limit")
        names = ["word/document.xml"] if path.suffix.lower() == ".docx" else sorted(
            (n for n in archive.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)),
            key=lambda n: int(re.search(r"(\d+)\.xml", n)[1]))
        for name in names:
            raw = archive.read(name)
            if b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
                raise ValueError("Unsupported XML declaration")
            root = ET.fromstring(raw)
            blocks = []

            def visit(el):
                tag = local(el)
                if tag == "tbl":
                    rows = ([text(cell) for cell in row if local(cell) == "tc"]
                            for row in el if local(row) == "tr")
                    blocks.extend(table_blocks(rows))
                elif tag == "p":
                    heading = any(local(x) == "pStyle" and any("heading" in v.lower()
                                  for v in x.attrib.values()) for x in el.iter())
                    blocks.append(("heading" if heading else "paragraph", text(el)))
                else:
                    for child in el:
                        visit(child)
            visit(root)
            yield blocks


def ocr(path):
    binary = shutil.which("tesseract")
    if not binary:
        raise ValueError("OCR requires installed Tesseract")
    result = subprocess.run([binary, str(path), "stdout"], capture_output=True, timeout=30)
    if result.returncode:
        raise ValueError("OCR could not read the image")
    return result.stdout.decode("utf-8", "replace")


def pages(path):
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        from pypdf import PdfReader
        reader = PdfReader(path)
        def extract():
            for i, page in enumerate(reader.pages, 1):
                text = page.extract_text() or ""
                if not text.strip() and shutil.which("tesseract") and shutil.which("pdftoppm"):
                    with tempfile.TemporaryDirectory() as temp:
                        prefix = Path(temp) / "page"
                        proc = subprocess.run(["pdftoppm","-f",str(i),"-l",str(i),"-singlefile","-scale-to",
                            "1800","-png",str(path),str(prefix)], capture_output=True, timeout=30)
                        if proc.returncode == 0:
                            text = ocr(prefix.with_suffix(".png"))
                yield pdf_blocks(text)
        return len(reader.pages), extract()
    if suffix in {".docx", ".pptx"}:
        blocks = list(office_pages(path))
        return len(blocks), blocks
    if suffix in {".jpg", ".jpeg", ".png"}:
        return 1, [[("paragraph", ocr(path))]]
    raw = path.read_bytes()
    encoding = "utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    try:
        text = raw.decode(encoding)
    except UnicodeError:
        raise ValueError("Text must be UTF-8 or UTF-16 with a byte-order mark") from None
    if "\x00" in text:
        raise ValueError("Text contains binary data or an unsupported encoding")
    if suffix == ".csv":
        return 1, [list(table_blocks(iter(csv.reader(io.StringIO(text), strict=True))))]
    blocks = []
    for part in re.split(r"\n\s*\n|(?=^#{1,6} )", text, flags=re.M):
        lines = part.splitlines()
        if lines and re.match(r"^#{1,6} ", lines[0]):
            blocks.append(("heading", lines.pop(0).lstrip("# ")))
        blocks.append(("paragraph", "\n".join(lines)))
    return 1, [blocks]
