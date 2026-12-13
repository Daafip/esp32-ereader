"""A PDF with text -> chapters of blocks, as extract.py makes them of an EPUB.

Two steps:

1. :func:`pdf_lines` reads the PDF with pdfminer.six into *lines*: per page, each line's
   text, left and right edge, baseline (from the top) and font size, plus the top-level
   bookmarks and the metadata. The browser (firmware/web/bookprep.js) does the same with
   PDF.js; the two libraries read awkward PDFs a little differently, so this step is
   only alike, not identical.
2. :func:`reflow` turns lines into a book: running headers, footers and page numbers
   out, paragraphs from indents, gaps and lines that end early, verse line breaks,
   words joined again across hyphenated line ends, drop caps, headings by size, and
   chapters at the bookmarks (or at the headings). bookprep.js's reflowPdf() is a port
   of it: the same lines give the same book (tests/test_webport.py).

Only text: no columns, tables, footnotes or pictures; a scanned PDF has no text.
Non-ASCII characters are written as escapes on purpose.
"""

from __future__ import annotations

import math
import re
import unicodedata
from itertools import pairwise
from pathlib import Path

from .extract import Block, Book, Chapter

# --- step 2: lines -> book (keep in step with reflowPdf() in bookprep.js) ---------------

# a paragraph may end after these
_TERMINAL = (
    '.!?:;"\N{RIGHT DOUBLE QUOTATION MARK}\N{RIGHT SINGLE QUOTATION MARK}'
    "\N{RIGHT-POINTING DOUBLE ANGLE QUOTATION MARK})\N{HORIZONTAL ELLIPSIS}"
)
_HYPHENS = "-\N{HYPHEN}\N{SOFT HYPHEN}"  # a word broken at the line end
_DASHES = "\N{EM DASH}\N{EN DASH}"
_PAGE_NUMBER = re.compile(r"[0-9ivxlcIVXLC]+")
_DOCUMENT_NAME = re.compile(r"\.(docx?|odt|rtf|pages|indd|tex|txt|pdf)$", re.I)


def js_round(x: float) -> int:
    """Math.round(): halves round up (Python's round() rounds them to even)."""
    return math.floor(x + 0.5)


def _half(x: float) -> float:
    return js_round(x * 2) / 2


def _mode(pairs) -> float | None:
    """The value with the most weight; on a tie the one that got there first."""
    count: dict[float, float] = {}
    best, best_n = None, 0.0
    for value, weight in pairs:
        n = count.get(value, 0) + weight
        count[value] = n
        if n > best_n:
            best, best_n = value, n
    return best


def _cat(ch: str) -> str:
    return unicodedata.category(ch)


def _letter(ch: str) -> bool:
    return _cat(ch)[0] == "L"


def _words(text: str) -> list[tuple[int, int]]:
    """Spans of words: letters, and letters joined by single hyphens ("zwart-wit")."""
    spans, i, n = [], 0, len(text)
    while i < n:
        if not _letter(text[i]):
            i += 1
            continue
        j = i
        while j < n and _letter(text[j]):
            j += 1
        while j + 1 < n and text[j] == "-" and _letter(text[j + 1]):
            j += 1
            while j < n and _letter(text[j]):
                j += 1
        spans.append((i, j))
        i = j
    return spans


def _word_before_end(text: str) -> str:
    """The word that ends where `text` ends ("" if it doesn't end in a letter)."""
    spans = _words(text)
    return text[spans[-1][0] :] if spans and spans[-1][1] == len(text) else ""


def _leading_letters(text: str) -> str:
    j = 0
    while j < len(text) and _letter(text[j]):
        j += 1
    return text[:j]


def _signature(text: str) -> str:
    return re.sub(r"[0-9]+", "#", text.lower())


def _is_furniture_text(text: str) -> bool:
    return bool(_PAGE_NUMBER.fullmatch(text)) or not any(_cat(c)[0] in "LN" for c in text)


def reflow(doc: dict, file_name: str = "book.pdf") -> Book:
    """Lines (as pdf_lines() makes them) -> a book of chapters, headings and paragraphs."""
    pages = doc["pages"]
    every = [(i, line) for i, page in enumerate(pages) for line in page["lines"]]
    if not every:
        raise ValueError("no text in this PDF: is it a scan? Only PDFs with text work")

    # The body: the size most text is set in.
    body = _mode((_half(ln["size"]), len(ln["text"])) for _, ln in every)

    # 1. Page furniture: the top and bottom two lines of a page when they repeat on
    #    many pages (digits aside), are page numbers or symbols, or small print.
    edges: list[set[int]] = []
    for page in pages:
        order = sorted(range(len(page["lines"])), key=lambda k: page["lines"][k]["y"])
        edges.append(set(order[:2] + order[-2:]))
    seen: dict[str, int] = {}
    for page, edge in zip(pages, edges, strict=True):
        for sig in {_signature(page["lines"][k]["text"]) for k in edge}:
            seen[sig] = seen.get(sig, 0) + 1
    repeat = max(3, len(pages) * 0.2)

    def furniture(i: int, k: int) -> bool:
        ln = pages[i]["lines"][k]
        return k in edges[i] and (
            seen[_signature(ln["text"])] >= repeat
            or _is_furniture_text(ln["text"])
            or (ln["size"] < body * 0.85 and len(ln["text"]) < 60)
        )

    lines = [
        {**ln, "page": i}
        for i, page in enumerate(pages)
        for k, ln in enumerate(page["lines"])
        if not furniture(i, k)
    ]

    # 2. Each page's left and right text edge, and the line pitch.
    def is_body(ln: dict) -> bool:
        return abs(ln["size"] - body) <= body * 0.08

    left, right = [], []
    for i in range(len(pages)):
        b = [ln for ln in lines if ln["page"] == i and is_body(ln)]
        left.append(_mode((js_round(ln["x0"]), 1) for ln in b) if b else 0)
        right.append(max(ln["x1"] for ln in b) if b else 0)
    pitch = (
        _mode(
            (_half(b["y"] - a["y"]), 1)
            for a, b in pairwise(lines)
            if a["page"] == b["page"] and is_body(a) and is_body(b) and b["y"] > a["y"]
        )
        or body * 1.2
    )

    # 3. The document's own words tell a broken word from a real hyphen. When they
    #    can't, do what the document mostly does where they can.
    words = {ln["text"][s:e].lower() for ln in lines for s, e in _words(ln["text"])}
    joins = keeps = 0
    for a, b in pairwise(lines):
        if len(a["text"]) < 2 or a["text"][-1] not in _HYPHENS:
            continue
        head, tail = _word_before_end(a["text"][:-1]), _leading_letters(b["text"])
        if not head or not tail or _cat(tail[0]) != "Ll":
            continue
        if (head + tail).lower() in words:
            joins += 1
        elif (head + "-" + tail).lower() in words:
            keeps += 1
    keep_by_default = keeps > joins

    # 4. Headings and paragraphs.
    blocks: list[dict] = []
    para: dict | None = None
    prev: dict | None = None
    drop_cap = ""
    for ln in lines:
        text = ln["text"]
        heading = ln["size"] >= body * 1.18 and len(text) < 150
        if heading and len(text) == 1 and _cat(text) == "Lu":  # a drop cap
            para, prev, drop_cap = None, ln, text
            continue
        if drop_cap and not heading:
            para = {"kind": "text", "text": drop_cap + text, "page": ln["page"], "y": ln["y"]}
            blocks.append(para)
            prev, drop_cap = ln, ""
            continue
        drop_cap = ""
        if heading:
            para = None
            last = blocks[-1] if blocks else None
            if (
                last is not None
                and last["kind"] == "heading"
                and prev is not None
                and prev["page"] == ln["page"]
                and ln["y"] - prev["y"] < 2.2 * ln["size"]
            ):
                last["text"] += " " + text  # a heading over more lines
            else:
                blocks.append({"kind": "heading", "text": text, "page": ln["page"], "y": ln["y"]})
            prev = ln
            continue
        start = para is None
        sep = " "
        if para is not None and prev is not None:
            gap = ln["y"] - prev["y"] if prev["page"] == ln["page"] else pitch
            indent = body * 0.5
            indented = ln["x0"] > left[ln["page"]] + indent and not (
                prev["x0"] > left[prev["page"]] + indent and abs(ln["x0"] - prev["x0"]) < 1
            )
            first_word = len(text.split(" ")[0]) + 1
            char_w = (ln["x1"] - ln["x0"]) / max(1, len(text))
            ended_early = right[prev["page"]] - prev["x1"] > first_word * char_w
            if gap > pitch * 1.45 or gap < 0 or indented:
                start = True
            elif ended_early:
                if prev["text"][-1] in _TERMINAL:
                    start = True
                else:
                    sep = "\n"  # a line break of its own: verse, an address
        if start:
            para = {"kind": "text", "text": text, "page": ln["page"], "y": ln["y"]}
            blocks.append(para)
        else:
            para["text"] = _join(para["text"], text, sep, words, keep_by_default)
        prev = ln

    # 5. Chapters: at the bookmarks, or at the headings when there are fewer than three.
    if len(doc["outline"]) >= 3:
        starts = sorted(doc["outline"], key=lambda o: (o["page"], o["y"]))
    else:
        starts = [
            {"title": b["text"], "page": b["page"], "y": b["y"]}
            for b in blocks
            if b["kind"] == "heading"
        ]
    chapters: list[Chapter] = []
    k = 0
    for b in blocks:
        while k < len(starts) and (
            starts[k]["page"] < b["page"]
            or (starts[k]["page"] == b["page"] and starts[k]["y"] <= b["y"] + 2)
        ):
            chapters.append(Chapter(starts[k]["title"]))
            k += 1
        if not chapters:
            chapters.append(Chapter(None))
        chapters[-1].blocks.append(Block(b["kind"], b["text"]))

    meta = doc["meta"]
    title = meta.get("title", "").strip()
    if not title or _DOCUMENT_NAME.search(title):
        title = re.sub(r"\.[^.]*$", "", Path(file_name).name)
    return Book(
        title=title,
        author=meta.get("author", "").strip(),
        language=meta.get("language", "").strip() or None,
        chapters=[c for c in chapters if c.blocks],
    )


def _join(text: str, line: str, sep: str, words: set[str], keep_by_default: bool) -> str:
    """A paragraph's text with its next line."""
    if sep == " " and text[-1] == "\N{SOFT HYPHEN}":  # a soft hyphen: always a broken word
        return text[:-1] + line
    if sep == " " and len(text) >= 2 and text[-1] in _HYPHENS and text[-2] != " ":
        head, tail = _word_before_end(text[:-1]), _leading_letters(line)
        if not head or not tail:
            return text[:-1] + "-" + line  # 1914-1918: the hyphen stays, no space
        keep = _cat(tail[0]) == "Lu" or (
            (head + tail).lower() not in words
            and ((head + "-" + tail).lower() in words or keep_by_default)
        )
        return text[:-1] + ("-" if keep else "") + line
    if sep == " " and text[-1] in _DASHES and len(text) >= 2 and text[-2] != " ":
        return text + line  # "woord\N{EM DASH}woord": no space after the dash either
    return text + sep + line


# --- step 1: PDF -> lines (pdfminer.six; bookprep.js uses PDF.js) -------------------------

_LIGATURES = re.compile("[\N{LATIN SMALL LIGATURE FF}-\N{LATIN SMALL LIGATURE ST}]")
_CONTROL = re.compile(r"[\x00-\x1f\x7f]|\(cid:\d+\)")  # unmapped glyphs


def _clean(text: str) -> str:
    text = _LIGATURES.sub(lambda m: unicodedata.normalize("NFKC", m.group()), text)
    return " ".join(_CONTROL.sub("", text).split())


def lines_from_runs(runs) -> list[dict]:
    """Runs of text in drawing order, as (text, x, y, size, width) with y the baseline
    from the top -> lines. A line ends where the baseline moves or the text goes back
    left; a space goes in where there's a gap (many PDFs draw none)."""
    lines: list[dict] = []
    line: dict | None = None

    def r1(v: float) -> float:  # as bookprep.js rounds
        return js_round(v * 10) / 10

    def close() -> None:
        if line is not None:
            text = _clean(line["text"])
            if text:
                lines.append({
                    "text": text, "x0": r1(line["x0"]), "x1": r1(line["x1"]), "y": r1(line["y"]),
                    "size": r1(line["sum"] / line["chars"]) if line["chars"] else 0,
                })  # fmt: skip

    for text, x, y, size, width in runs:
        if not text or (line is None and text.isspace()):  # a line starts at its first letter
            continue
        if line is not None and (
            abs(y - line["y"]) > 0.4 * max(size, line["size0"]) or x < line["x1"] - size
        ):
            close()
            line = None
        if line is None:
            line = {"text": "", "x0": x, "x1": x, "y": y, "size0": size, "sum": 0.0, "chars": 0}
        raised_initial = len(line["text"]) == 1 and line["size0"] >= 1.5 * size
        if (
            x - line["x1"] > 0.15 * size
            and line["text"]
            and not line["text"][-1].isspace()
            and not text[0].isspace()
            and not raised_initial  # a big first letter on the line's baseline
        ):
            line["text"] += " "
        line["text"] += text
        line["x1"] = max(line["x1"], x + width)
        visible = sum(1 for c in text if not c.isspace())
        line["sum"] += size * visible
        line["chars"] += visible
    close()
    return lines


def _chars(obj):
    from pdfminer.layout import LTChar, LTContainer

    for item in obj:
        if isinstance(item, LTChar):
            yield item
        elif isinstance(item, LTContainer):
            yield from _chars(item)


def _text(value) -> str:
    from pdfminer.pdftypes import resolve1
    from pdfminer.psparser import PSLiteral
    from pdfminer.utils import decode_text

    value = resolve1(value)
    if isinstance(value, bytes):
        return decode_text(value)
    if isinstance(value, PSLiteral):
        return str(value.name)
    return value if isinstance(value, str) else ""


def _destination(doc, dest, action):
    """A bookmark's target as an explicit destination [page, /XYZ, left, top, zoom]."""
    from pdfminer.pdftypes import resolve1
    from pdfminer.psparser import PSLiteral

    if dest is None and action is not None:
        action = resolve1(action)
        if isinstance(action, dict) and getattr(action.get("S"), "name", None) == "GoTo":
            dest = action.get("D")
    dest = resolve1(dest)
    if isinstance(dest, (bytes, str, PSLiteral)):
        name = dest.name if isinstance(dest, PSLiteral) else dest
        try:
            dest = resolve1(doc.get_dest(name))
        except Exception:  # pdfminer raises KeyError or PDFDestinationNotFound
            return None
    if isinstance(dest, dict):
        dest = resolve1(dest.get("D"))
    return dest if isinstance(dest, list) and dest else None


def pdf_lines(path: Path) -> dict:
    """Read a PDF into lines (see the module's docstring)."""
    from pdfminer.converter import PDFPageAggregator
    from pdfminer.pdfdocument import PDFDocument, PDFNoOutlines
    from pdfminer.pdfinterp import PDFPageInterpreter, PDFResourceManager
    from pdfminer.pdfpage import PDFPage
    from pdfminer.pdfparser import PDFParser
    from pdfminer.pdftypes import PDFObjRef, resolve1

    with open(path, "rb") as f:
        doc = PDFDocument(PDFParser(f))
        manager = PDFResourceManager()
        device = PDFPageAggregator(manager, laparams=None)
        interpreter = PDFPageInterpreter(manager, device)
        pages, tops, page_index = [], [], {}
        for i, page in enumerate(PDFPage.create_pages(doc)):
            page_index[page.pageid] = i
            interpreter.process_page(page)
            layout = device.get_result()
            x0, _, _, top = layout.bbox
            runs = (
                (c.get_text(), c.x0 - x0, top - c.matrix[5], c.size, c.x1 - c.x0)
                for c in _chars(layout)
                if c.upright
            )
            pages.append({"w": layout.width, "h": layout.height, "lines": lines_from_runs(runs)})
            tops.append(top)

        outline = []
        try:
            entries = list(doc.get_outlines())
        except PDFNoOutlines:
            entries = []
        for level, title, dest, action, _ in entries:
            target = _destination(doc, dest, action) if level == 1 else None
            if target is None:
                continue
            ref = target[0]
            page = page_index.get(ref.objid) if isinstance(ref, PDFObjRef) else ref
            if not isinstance(page, int) or not 0 <= page < len(pages):
                continue
            kind = getattr(resolve1(target[1]), "name", "") if len(target) > 1 else ""
            at = {"XYZ": 3, "FitH": 2, "FitBH": 2}.get(kind)
            top = resolve1(target[at]) if at is not None and len(target) > at else None
            y = tops[page] - top if isinstance(top, (int, float)) else 0
            outline.append(
                {"title": _clean(_text(title)), "page": page, "y": js_round(y * 10) / 10}
            )

        info = doc.info[0] if doc.info else {}
        meta = {
            "title": _clean(_text(info.get("Title"))),
            "author": _clean(_text(info.get("Author"))),
            "language": _clean(_text(doc.catalog.get("Lang"))),
        }
    return {"meta": meta, "outline": outline, "pages": pages}


def pdf_meta(path: Path) -> tuple[str, list[str]]:
    """Title and authors from the PDF's document information, without reading its pages
    (the book server's library). "" for a title that is only a file name."""
    from pdfminer.pdfdocument import PDFDocument
    from pdfminer.pdfparser import PDFParser

    with open(path, "rb") as f:
        info = PDFDocument(PDFParser(f)).info
        info = info[0] if info else {}
        title = _clean(_text(info.get("Title")))
        author = _clean(_text(info.get("Author")))
    if _DOCUMENT_NAME.search(title):
        title = ""
    authors = [a.strip() for a in re.split(r";| & ", author) if a.strip()]
    return title, authors


def extract_pdf(path: Path) -> Book:
    from pdfminer.pdfdocument import PDFPasswordIncorrect

    try:
        doc = pdf_lines(path)
    except PDFPasswordIncorrect as e:
        raise ValueError("this PDF needs a password") from e
    return reflow(doc, Path(path).name)
