"""A minimal PDF writer for the tests: text put exactly where a test says, in the
standard Times and Helvetica fonts (WinAnsi), with bookmarks and document information.
Both PDF readers (pdfminer.six here, PDF.js in the browser) must read it back."""

from __future__ import annotations

from pathlib import Path

FONTS = {"F1": "Times-Roman", "F2": "Times-Bold", "F3": "Helvetica"}


def text_width(text: str, size: float, font: str = "F1") -> float:
    """Width of `text` in a standard font (pdfminer's copy of the Adobe metrics)."""
    from pdfminer.fontmetrics import FONT_METRICS

    widths = FONT_METRICS[FONTS[font]][1]
    return sum(widths.get(c, 500) for c in text) * size / 1000


def _string(text: str) -> bytes:
    raw = text.encode("cp1252")
    return b"(" + raw.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)") + b")"


def write_pdf(
    path: Path,
    pages: list[list[tuple]],
    *,
    size: tuple[float, float] = (420, 595),
    outline: list[tuple[str, int, float]] = (),
    title: str = "",
    author: str = "",
    lang: str = "",
) -> Path:
    """pages: per page a list of (text, x, y from the top, font size[, font[, width]])
    with font "F1" (Times), "F2" (Times bold) or "F3" (Helvetica), and a width to
    justify the line to (word spacing); outline: (title, page, y from the top)."""
    w, h = size
    objs: list[bytes] = []  # object n is objs[n - 1]

    def add(body: bytes) -> int:
        objs.append(body)
        return len(objs)

    catalog = add(b"")  # filled in at the end
    pages_obj = add(b"")
    fonts = {
        name: add(
            f"<< /Type /Font /Subtype /Type1 /BaseFont /{base} "
            f"/Encoding /WinAnsiEncoding >>".encode()
        )
        for name, base in FONTS.items()
    }
    resources = (
        b"<< /Font << " + b" ".join(f"/{n} {o} 0 R".encode() for n, o in fonts.items()) + b" >> >>"
    )
    page_objs = []
    for runs in pages:
        ops = []
        for run in runs:
            text, x, y, pt = run[:4]
            font = run[4] if len(run) > 4 else "F1"
            spaces = text.count(" ")
            tw = 0.0
            if len(run) > 5 and spaces:
                tw = (run[5] - text_width(text, pt, font)) / spaces
            ops.append(f"BT /{font} {pt} Tf {tw:.4f} Tw 1 0 0 1 {x} {h - y} Tm ".encode()
                       + _string(text) + b" Tj ET")  # fmt: skip
        stream = b"\n".join(ops)
        content = add(b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream")
        page_objs.append(add(
            f"<< /Type /Page /Parent {pages_obj} 0 R /MediaBox [0 0 {w} {h}] "
            f"/Contents {content} 0 R /Resources ".encode() + resources + b" >>"
        ))  # fmt: skip
    kids = " ".join(f"{p} 0 R" for p in page_objs)
    objs[pages_obj - 1] = f"<< /Type /Pages /Kids [{kids}] /Count {len(page_objs)} >>".encode()

    extra = b""
    if outline:
        root = add(b"")
        items = [len(objs) + 1 + i for i in range(len(outline))]
        for i, (name, page, y) in enumerate(outline):
            links = f"/Parent {root} 0 R"
            if i:
                links += f" /Prev {items[i - 1]} 0 R"
            if i + 1 < len(items):
                links += f" /Next {items[i + 1]} 0 R"
            add(b"<< /Title " + _string(name) + f" {links} /Dest [{page_objs[page]} 0 R "
                f"/XYZ 0 {h - y} null] >>".encode())  # fmt: skip
        objs[root - 1] = (f"<< /Type /Outlines /First {items[0]} 0 R /Last {items[-1]} 0 R "
                          f"/Count {len(items)} >>").encode()  # fmt: skip
        extra += f" /Outlines {root} 0 R".encode()
    if lang:
        extra += b" /Lang " + _string(lang)
    objs[catalog - 1] = f"<< /Type /Catalog /Pages {pages_obj} 0 R".encode() + extra + b" >>"
    info = add(b"<< /Title " + _string(title) + b" /Author " + _string(author) + b" >>")

    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = []
    for n, body in enumerate(objs, 1):
        offsets.append(len(out))
        out += f"{n} 0 obj\n".encode() + body + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    out += b"".join(f"{o:010d} 00000 n \n".encode() for o in offsets)
    out += (f"trailer\n<< /Size {len(objs) + 1} /Root {catalog} 0 R /Info {info} 0 R >>\n"
            f"startxref\n{xref}\n%%EOF\n").encode()  # fmt: skip
    Path(path).write_bytes(bytes(out))
    return Path(path)
