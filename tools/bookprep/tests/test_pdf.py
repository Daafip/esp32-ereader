"""PDFs with text: reading them (pdfminer.six) and reflowing their lines into a book."""

import json
import urllib.error
from pathlib import Path

import pytest
from pdfcases import (
    HYPHEN_TEXT,
    RIGHT,
    SAMPLE_CHAPTERS,
    drawn,
    hyphen_doc,
    sample_doc,
    sample_pdf,
)
from pdfwriter import write_pdf

from bookprep.cli import main
from bookprep.extract import extract
from bookprep.library import Library
from bookprep.pdf import js_round, pdf_lines, reflow
from bookprep.pdfjs import PIN, integrity, pdfjs_files
from bookprep.t5b import T5BFile

ROOT = Path(__file__).resolve().parents[3]


def chapters(book):
    return [(c.title, [(b.kind, b.text) for b in c.blocks]) for c in book.chapters]


def test_js_round_rounds_halves_up_as_javascript():
    assert [js_round(x) for x in (2.5, 3.5, -2.5, 0.49, 10.25 * 2)] == [3, 4, -2, 0, 21]


def test_reflow_makes_chapters_headings_and_paragraphs():
    """Running header and page numbers out; drop cap, indents, a gap, verse, hyphens of
    every kind, an em dash at the line end, a paragraph over a page break, a heading
    over two lines; chapters at the headings (no bookmarks)."""
    book = reflow(sample_doc(), "sample.pdf")
    assert chapters(book) == SAMPLE_CHAPTERS
    assert (book.title, book.author, book.language) == ("sample", "A. Writer", "en")


def test_reflow_uses_three_or_more_bookmarks_for_chapters():
    book = reflow(sample_doc(outline=True, title="Microsoft Word - notes.docx"), "notes.pdf")
    assert [c.title for c in book.chapters] == ["One", "Two", "Three"]
    assert [c.blocks for c in book.chapters] == [c.blocks for c in reflow(sample_doc()).chapters]
    assert book.title == "notes"  # a word processor's file name is no title


def test_reflow_keeps_hyphens_where_the_document_mostly_does():
    book = reflow(hyphen_doc())
    assert chapters(book) == [(None, [("text", HYPHEN_TEXT)])]


def test_reflow_refuses_a_pdf_without_text():
    with pytest.raises(ValueError, match="no text"):
        reflow({"meta": {}, "outline": [], "pages": [{"w": 420, "h": 595, "lines": []}]})


def test_pdf_lines_reads_back_what_was_drawn(tmp_path):
    doc = pdf_lines(sample_pdf(tmp_path / "sample.pdf"))
    assert doc["meta"] == {"title": "The Sample Book", "author": "A. Writer", "language": "en-GB"}
    assert [(o["title"], o["page"], o["y"]) for o in doc["outline"]] == [
        ("One", 0, 70), ("Two", 2, 110), ("Three", 3, 60),
    ]  # fmt: skip
    want = sample_doc()["pages"]
    assert len(doc["pages"]) == len(want)
    for got, page in zip(doc["pages"], want, strict=True):
        assert (got["w"], got["h"]) == (420, 595)
        assert [ln["text"] for ln in got["lines"]] == [drawn(ln["text"]) for ln in page["lines"]]
        for g, w in zip(got["lines"], page["lines"], strict=True):
            assert (g["x0"], g["y"], g["size"]) == (w["x0"], w["y"], w["size"])
            if w["x1"] == RIGHT and w["size"] == 10:  # justified
                assert g["x1"] == pytest.approx(RIGHT, abs=0.5)


def test_extract_reads_a_pdf_into_a_book(tmp_path):
    book = extract(sample_pdf(tmp_path / "sample.pdf"))
    assert (book.title, book.author, book.language) == ("The Sample Book", "A. Writer", "en-GB")
    assert [c.title for c in book.chapters] == ["One", "Two", "Three"]
    assert [blocks for _, blocks in chapters(book)] == [blocks for _, blocks in SAMPLE_CHAPTERS]


def test_cli_converts_a_pdf(tmp_path, font_path):
    pdf = sample_pdf(tmp_path / "Sample Book.pdf")
    assert main([str(pdf), "--font", str(font_path), "--out", str(tmp_path / "out")]) == 0
    t5b = T5BFile(tmp_path / "out" / "Sample_Book.t5b")
    assert t5b.header.title == "The Sample Book"
    assert [e.title for e in t5b.toc] == ["One", "Two", "Three"]
    report = (tmp_path / "out" / "Sample_Book.report.txt").read_text()
    assert "language: en-GB (hyphenation: en_GB)" in report


def test_cli_says_why_it_cannot_read_a_pdf(tmp_path, font_path, capsys):
    pdf = write_pdf(tmp_path / "scan.pdf", [[]])  # a page without text, as a scan
    assert main([str(pdf), "--font", str(font_path), "--out", str(tmp_path)]) == 1
    assert "scan.pdf: no text in this PDF" in capsys.readouterr().err


def test_library_takes_title_and_author_from_a_pdf(tmp_path):
    sample_pdf(tmp_path / "lib" / "a.pdf") if (tmp_path / "lib").mkdir() is None else None
    write_pdf(tmp_path / "lib" / "notes.pdf", [[("x", 40, 40, 10)]], title="report.docx",
              author="Jan; Piet & Klaas")  # fmt: skip
    books = {b.rel: b for b in Library(tmp_path / "lib").scan()}
    assert (books["a.pdf"].title, books["a.pdf"].authors) == ("The Sample Book", ("A. Writer",))
    assert (books["notes.pdf"].title, books["notes.pdf"].authors) == (
        "notes",
        ("Jan", "Piet", "Klaas"),
    )


def test_pdfjs_pin_matches_the_published_package(tmp_path):
    """firmware/web/pdfjs.json: the legacy build (older phone browsers), and integrity
    values the page can check. Fetched once from npm into the font cache."""
    pin = json.loads(PIN.read_text())
    assert set(pin["files"]) == {"pdf.min.mjs", "pdf.worker.min.mjs", "LICENSE"}
    assert all("/legacy/" in f["from"] for n, f in pin["files"].items() if n.endswith(".mjs"))
    try:
        files = pdfjs_files(ROOT / "firmware" / ".pio" / "fontcache")
    except (urllib.error.URLError, OSError) as e:
        pytest.skip(f"no PDF.js package: {e}")
    assert {n: integrity(d) for n, d in files.items()} == {
        n: f["integrity"] for n, f in pin["files"].items()
    }
    assert b"Apache License" in files["LICENSE"]
    assert pin["version"] in pin["tarball"]


def test_lines_join_a_raised_initial_to_its_word():
    from bookprep.pdf import lines_from_runs

    runs = [("T", 40, 110, 30, 18), ("his is it", 62, 110, 10, 40), ("next", 40, 124, 10, 20)]
    assert [ln["text"] for ln in lines_from_runs(runs)] == ["This is it", "next"]
