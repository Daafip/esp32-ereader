"""PDF test material: lines as pdf_lines() makes them, the book reflow() must make of
them, and PDFs drawn from the same lines (pdfwriter.py) for both PDF readers.

Used by test_pdf.py (Python), test_webport.py (bookprep.js gives the same book) and
test_web_e2e.py (the page reads the PDF)."""

from __future__ import annotations

from pathlib import Path

from pdfwriter import write_pdf

LEFT, RIGHT = 40, 380  # the text block (pt)
FULL = object()  # a line justified to the right edge


def line(text: str, x0: float, y: float, size: float = 10, x1=None) -> dict:
    """A line; x1 by default half an em per character (a rough Times)."""
    if x1 is FULL:
        x1 = RIGHT
    elif x1 is None:
        x1 = round(x0 + 0.5 * size * len(text), 1)
    return {"text": text, "x0": x0, "x1": x1, "y": y, "size": size}


def header() -> dict:
    return line("The Sample Book", 150, 30, 9)  # a running header on every page


def sample_doc(outline: bool = False, title: str = "") -> dict:
    """Four pages: running header and page numbers, a heading, a drop cap, indented
    paragraphs, hyphenation (joined, a real hyphen, a capital, a year range, a soft
    hyphen), an em dash at a line end, verse, a paragraph after a gap that runs on
    to the next page, a heading over two lines."""
    p0 = [
        header(),
        line("Chapter One", LEFT, 80, 16),
        line("T", LEFT, 124, 30),  # a drop cap on the second line's baseline
        line("his is the first line of the opening paragraph, set", 62, 110, x1=FULL),
        line("beside a drop cap that is two lines tall and it", 62, 124, x1=FULL),
        line("continues here with the infor-", LEFT, 138, x1=FULL),
        line("mation that the reader needs.", LEFT, 152),
        line("Here begins the second paragraph, which is in-", 52, 166, x1=FULL),
        line("dented as usual and it talks about well-", LEFT, 180, x1=FULL),
        line("known matters and a well-known fact, then 1914-", LEFT, 194, x1=FULL),
        line("1918 and the Noord-", LEFT, 208, x1=FULL),
        line("Holland coast, information again\N{EM DASH}", LEFT, 222, x1=FULL),
        line("and then the end.", LEFT, 236),
        line("1", 205, 570, 9),
    ]
    p1 = [
        header(),
        line("Roses are red,", 52, 70),
        line("violets are blue", LEFT, 84),
        line("sugar is sweet", LEFT, 98),
        line("and so are you.", LEFT, 112),
        line("A block paragraph after a gap that runs over", LEFT, 140, x1=FULL),
        line("2", 205, 570, 9),
    ]
    p2 = [
        header(),
        line("two lines with a soft hyphen in the mid\N{SOFT HYPHEN}", LEFT, 70, x1=FULL),
        line("dle of a word.", LEFT, 84),
        line("Chapter Two:", LEFT, 120, 16),
        line("A Longer Title", LEFT, 140, 16),
        line("Text of the second chapter.", 52, 170),
        line("3", 205, 570, 9),
    ]
    p3 = [
        header(),
        line("Chapter Three", LEFT, 70, 16),
        line("The last chapter has one line.", 52, 100),
        line("4", 205, 570, 9),
    ]
    marks = [("One", 0, 70), ("Two", 2, 110), ("Three", 3, 60)] if outline else []
    return {
        "meta": {"title": title, "author": "A. Writer", "language": "en"},
        "outline": [{"title": t, "page": p, "y": y} for t, p, y in marks],
        "pages": [{"w": 420, "h": 595, "lines": lines} for lines in (p0, p1, p2, p3)],
    }


SAMPLE_CHAPTERS = [
    ("Chapter One", [
        ("heading", "Chapter One"),
        ("text", "This is the first line of the opening paragraph, set beside a drop cap that "
                 "is two lines tall and it continues here with the information that the reader "
                 "needs."),
        ("text", "Here begins the second paragraph, which is indented as usual and it talks "
                 "about well-known matters and a well-known fact, then 1914-1918 and the "
                 "Noord-Holland coast, information again\N{EM DASH}and then the end."),
        ("text", "Roses are red,\nviolets are blue\nsugar is sweet\nand so are you."),
        ("text", "A block paragraph after a gap that runs over two lines with a soft hyphen "
                 "in the middle of a word."),
    ]),
    ("Chapter Two: A Longer Title", [
        ("heading", "Chapter Two: A Longer Title"),
        ("text", "Text of the second chapter."),
    ]),
    ("Chapter Three", [
        ("heading", "Chapter Three"),
        ("text", "The last chapter has one line."),
    ]),
]  # fmt: skip


def hyphen_doc() -> dict:
    """Where the document can tell, its line-end hyphens are real ones (long-term,
    old-fashioned): so where it can't (pre-fix), the hyphen stays too."""
    lines = [
        line("We have a long-", LEFT, 70, x1=FULL),
        line("term plan, a long-term view, an old-", LEFT, 84, x1=FULL),
        line("fashioned and old-fashioned way of the pre-", LEFT, 98, x1=FULL),
        line("fix.", LEFT, 112),
    ]
    return {
        "meta": {"title": "Hyphens"},
        "outline": [],
        "pages": [{"w": 420, "h": 595, "lines": lines}],
    }


HYPHEN_TEXT = (
    "We have a long-term plan, a long-term view, an old-fashioned and old-fashioned way "
    "of the pre-fix."
)


def reflow_docs() -> list[dict]:
    """Line documents for the Python/JS comparison."""
    return [
        sample_doc(),
        sample_doc(outline=True, title="Microsoft Word - notes.docx"),
        hyphen_doc(),
    ]


def drawn(text: str) -> str:
    """A line's text as sample_pdf() draws it."""
    return text.replace("\N{SOFT HYPHEN}", "-")


def sample_pdf(path: Path, outline: bool = True) -> Path:
    """sample_doc() drawn as a PDF: headings in Times bold, full lines justified."""
    doc = sample_doc(outline=outline)
    pages = []
    for page in doc["pages"]:
        runs = []
        for ln in page["lines"]:
            font = "F2" if ln["size"] == 16 else "F1"
            # drawn as a plain hyphen: pdfminer reads WinAnsi's soft hyphen (0xAD) as a space
            run = (drawn(ln["text"]), ln["x0"], ln["y"], ln["size"], font)
            if ln["x1"] == RIGHT and ln["size"] == 10:
                run += (RIGHT - ln["x0"],)
            runs.append(run)
        pages.append(runs)
    marks = [(o["title"], o["page"], o["y"]) for o in doc["outline"]]
    return write_pdf(
        path, pages, outline=marks, title="The Sample Book", author="A. Writer", lang="en-GB"
    )
