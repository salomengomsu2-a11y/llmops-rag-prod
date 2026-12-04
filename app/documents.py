"""app/documents.py - lecteurs de documents.

Interface du cours : read_document(path) renvoie une liste de tuples (titre, texte).
"""
import csv
import re

from docx import Document
from pypdf import PdfReader


# 1. Markdown Reader
def read_md(path):
    text = path.read_text(encoding="utf-8")
    sections = []
    heading = "Introduction"
    body = []

    for line in text.splitlines():
        match = re.match(r"^(#{1,3})\s+(.*)$", line)
        if match:
            if body and "\n".join(body).strip():
                sections.append((heading, "\n".join(body).strip()))
            heading = match.group(2).strip()
            body = []
        else:
            body.append(line)

    if body and "\n".join(body).strip():
        sections.append((heading, "\n".join(body).strip()))
    return sections


# 2. Word Reader
def read_docx(path):
    sections = []
    for paragraph in Document(str(path)).paragraphs:
        if paragraph.style.name.startswith("Heading"):
            sections.append((paragraph.text, ""))
        elif sections and paragraph.text.strip():
            heading, body = sections[-1]
            sections[-1] = (heading, body + paragraph.text + "\n")
    return sections


# 3. HTML Reader
def read_html(path):
    from html.parser import HTMLParser

    class TextExtractor(HTMLParser):
        def __init__(self):
            super().__init__()
            self.parts = []

        def handle_data(self, data):
            text = data.strip()
            if text:
                self.parts.append(text)

    parser = TextExtractor()
    parser.feed(path.read_text(encoding="utf-8"))
    text = "\n".join(parser.parts).strip()
    return [("Introduction", text)] if text else []


# 4. PDF Reader
def read_pdf(path):
    pages = PdfReader(path).pages
    return [
        (
            f"Page {number}",
            page.extract_text() or "",
        )
        for number, page in enumerate(pages, start=1)
    ]


# 5. CSV Reader
def read_csv(path):
    with open(path, encoding="utf-8") as handle:
        rows = list(csv.reader(handle))

    # The generator writes a provenance comment as the first row;
    # the real header follows.
    if rows and rows[0] and rows[0][0].startswith("#"):
        rows = rows[1:]

    if not rows:
        return []

    header, data = rows[0], rows[1:]
    sections = []

    for row in data:
        if not any(cell.strip() for cell in row):
            continue

        line = ", ".join(f"{column}: {value}" for column, value in zip(header, row))

        # Name the section after the first column that is not a date.
        label = next(
            (value for column, value in zip(header, row)
             if value.strip() and column.lower() not in ("date", "day")),
            "Row",
        )
        sections.append((label, line))

    return sections


# 6. Text Reader
def read_txt(path):
    text = path.read_text(encoding="utf-8").strip()
    return [("Introduction", text)] if text else []


# Dispatch
def read_document(path):
    suffix = path.suffix.lower()
    if suffix == ".md": return read_md(path)
    if suffix == ".docx": return read_docx(path)
    if suffix == ".pdf": return read_pdf(path)
    if suffix == ".csv": return read_csv(path)
    if suffix == ".txt": return read_txt(path)
    if suffix in (".html", ".htm"): return read_html(path)
    raise ValueError(
        f"Unsupported document type: {path.name}"
    )


if __name__ == "__main__":
    # Test (ajoute pour verifier) : python -m app.documents
    from app.config import DOCUMENTS_DIR

    files = sorted(p for p in DOCUMENTS_DIR.iterdir() if p.name != "manifest.json")
    total = empty = 0
    for p in files:
        sections = read_document(p)
        total += len(sections)
        empty += sum(1 for _, text in sections if not text.strip())
        flag = "  <-- ECHEC SILENCIEUX ?" if not sections else ""
        print(f"{p.name:45} {len(sections):4} sections{flag}")
    print(f"\n{len(files)} fichiers lus, {total} sections, {empty} sections vides")