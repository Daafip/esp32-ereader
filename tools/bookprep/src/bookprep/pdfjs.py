"""PDF.js for the reader's web page: the files firmware/web/pdfjs.json pins, taken from
npm's tarball of pdfjs-dist, cached and checked (the tarball by SHA-256, each file by
its integrity hash, as the page checks it again when it loads them).

The page doesn't carry PDF.js (half a megabyte, gzipped): it loads it from the update
site, GitHub Pages, where tools/make_installer.py writes ``pdfjs/<version>/``; the dev
server serves the same files itself. Standard library only: make_installer.py runs
this without pixi.
"""

from __future__ import annotations

import base64
import hashlib
import json
import tarfile
import urllib.request
from pathlib import Path

PIN = Path(__file__).resolve().parents[4] / "firmware" / "web" / "pdfjs.json"


def pin() -> dict:
    return json.loads(PIN.read_text(encoding="utf-8"))


def integrity(data: bytes) -> str:
    """Subresource Integrity value (as in pdfjs.json and fetch(..., {integrity}))."""
    return "sha384-" + base64.b64encode(hashlib.sha384(data).digest()).decode()


def pdfjs_files(cache: Path) -> dict[str, bytes]:
    """The pinned files by name (pdf.min.mjs, pdf.worker.min.mjs, LICENSE)."""
    p = pin()
    tarball = Path(cache) / f"pdfjs-dist-{p['version']}.tgz"
    if not tarball.exists():
        tarball.parent.mkdir(parents=True, exist_ok=True)
        tmp = tarball.with_suffix(".part")
        with urllib.request.urlopen(p["tarball"], timeout=120) as r:
            tmp.write_bytes(r.read())
        tmp.replace(tarball)
    digest = hashlib.sha256(tarball.read_bytes()).hexdigest()
    if digest != p["sha256"]:
        raise ValueError(
            f"{tarball.name}: SHA-256 {digest} does not match the pinned {p['sha256']}"
        )
    files = {}
    with tarfile.open(tarball) as t:
        for name, spec in p["files"].items():
            member = t.extractfile(spec["from"])
            if member is None:
                raise ValueError(f"{tarball.name}: no {spec['from']}")
            data = member.read()
            if integrity(data) != spec["integrity"]:
                raise ValueError(f"{name}: integrity {integrity(data)} is not the pinned one")
            files[name] = data
    return files


def write_pdfjs(site: Path, cache: Path) -> Path:
    """The pinned files into ``<site>/pdfjs/<version>/``, as the page looks for them."""
    out = Path(site) / "pdfjs" / pin()["version"]
    out.mkdir(parents=True, exist_ok=True)
    for name, data in pdfjs_files(cache).items():
        (out / name).write_bytes(data)
    return out
