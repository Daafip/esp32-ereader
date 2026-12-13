"""The development server implements the reader's web API (same contract as
firmware/src/transfer.cpp); these tests pin that contract down."""

import json
import threading
import urllib.error
import urllib.request
import zlib
from pathlib import Path

import pytest
from PIL import Image

from bookprep.devserver import is_safe_name, make_server
from bookprep.t5b import TocEntry, pack_page, write_t5b

CODE = "4821"


@pytest.fixture
def server(tmp_path):
    srv = make_server(tmp_path, CODE, port=0, fonts=False)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}", tmp_path
    srv.shutdown()


def call(url, method="GET", data=None, headers=None):
    req = urllib.request.Request(url, data=data, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def upload(base, kind, name, data, code=CODE):
    return post_file(f"{base}/api/upload?kind={kind}&k={code}", name, data)


def post_file(url, name, data):
    boundary = "----t5test"
    body = (
        (
            f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{name}"\r\n'
            "Content-Type: application/octet-stream\r\n\r\n"
        ).encode()
        + data
        + f"\r\n--{boundary}--\r\n".encode()
    )
    return call(url, "POST", body, {"Content-Type": f"multipart/form-data; boundary={boundary}"})


def t5b_bytes(tmp_path: Path, title="Testboek", w=250, h=122) -> bytes:
    path = tmp_path / "make.t5b"
    page = pack_page(Image.new("1", (w, h), 1))
    write_t5b(path, title=title, author="A", page_w=w, page_h=h, toc=[TocEntry(0, "Een")],
              pages=[page, page])  # fmt: skip
    return path.read_bytes()


def info(base):
    status, body = call(f"{base}/api/info?k={CODE}")
    assert status == 200
    return json.loads(body)


def test_page_and_converter_assets_are_served(server):
    base, _ = server
    for path in ("/", "/bookprep.js", "/hyph/index.json", "/hyph/nl_NL.txt"):
        status, body = call(base + path)
        assert status == 200, path
        assert body
    assert "nl" in json.loads(call(base + "/hyph/index.json")[1])["aliases"]


def test_pdf_original_is_kept_for_restyling(server, tmp_path):
    """A PDF's original goes to /books/.src as an EPUB's does (firmware 2.4.0 on)."""
    base, root = server
    assert upload(base, "book", "rapport.t5b", t5b_bytes(tmp_path))[0] == 200
    assert upload(base, "source", "rapport.pdf", b"%PDF-1.4 fake")[0] == 200
    assert info(base)["books"][0]["source"] == "rapport.pdf"
    status, body = call(f"{base}/file?kind=source&name=rapport.pdf&k={CODE}")
    assert (status, body) == (200, b"%PDF-1.4 fake")
    assert call(f"{base}/api/book?file=rapport.t5b&k={CODE}", "DELETE")[0] == 200
    assert not (root / "sd" / "books" / ".src" / "rapport.pdf").exists()


def test_pdfjs_is_served_where_the_page_looks_for_it(server):
    """The reader's page loads PDF.js from GitHub Pages; the dev server serves it itself
    (/api/info pdfjsSite), with the pin the page fetches (pdfjs.json)."""
    from bookprep.pdfjs import integrity

    base, _ = server
    assert info(base)["pdfjsSite"] == "/"
    status, body = call(f"{base}/pdfjs.json")
    assert status == 200
    pin = json.loads(body)
    status, body = call(f"{base}/pdfjs/{pin['version']}/pdf.min.mjs")
    if status == 503:
        pytest.skip("no PDF.js package (offline)")
    assert status == 200 and integrity(body) == pin["files"]["pdf.min.mjs"]["integrity"]
    assert call(f"{base}/pdfjs/0.0.1/pdf.min.mjs")[0] == 404
    assert call(f"{base}/pdfjs/{pin['version']}/other.mjs")[0] == 404


def test_code_required(server):
    base, _ = server
    assert call(f"{base}/api/info")[0] == 403
    assert call(f"{base}/api/info?k=0000")[0] == 403
    assert upload(base, "book", "x.t5b", b"", code="0000")[0] == 403


def test_upload_book_source_meta_font_and_restyle_flow(server, tmp_path):
    base, root = server
    status, body = upload(base, "book", "boek.t5b", t5b_bytes(tmp_path))
    assert status == 200
    assert json.loads(body)["title"] == "Testboek"
    assert upload(base, "source", "boek.epub", b"PK fake epub")[0] == 200
    assert upload(base, "meta", "boek.json", json.dumps({"size": 14}).encode())[0] == 200
    assert upload(base, "font", "Mijn Font.ttf", b"\0\1\0\0 fake")[0] == 200

    data = info(base)
    (book,) = data["books"]
    assert book == {"file": "boek.t5b", "folder": "", "title": "Testboek", "author": "A",
                    "pages": 2, "size": book["size"], "screen": "t5-213", "position": 0,
                    "progress": 0, "cover": False, "marks": 0, "source": "boek.epub"}  # fmt: skip
    assert data["fonts"] == [{"name": "Mijn Font.ttf", "size": 9}]

    assert call(f"{base}/file?kind=source&name=boek.epub&k={CODE}")[1] == b"PK fake epub"
    assert json.loads(call(f"{base}/file?kind=meta&name=boek.json&k={CODE}")[1]) == {"size": 14}
    assert call(f"{base}/file?kind=source&name=boek.epub")[0] == 403

    assert call(f"{base}/api/book?file=boek.t5b&k={CODE}", "DELETE")[0] == 200
    assert info(base)["books"] == []
    assert not list((root / "sd" / "books" / ".src").iterdir())  # original and settings gone
    assert call(f"{base}/api/font?name=Mijn%20Font.ttf&k={CODE}", "DELETE")[0] == 200
    assert info(base)["fonts"] == []


def test_uploads_are_validated(server, tmp_path):
    base, root = server
    assert upload(base, "book", "boek.t5b", b"not a book")[0] == 400
    assert upload(base, "book", "klein.t5b", t5b_bytes(tmp_path, w=212, h=104))[0] == 400
    assert upload(base, "book", "boek.epub", t5b_bytes(tmp_path))[0] == 400
    assert upload(base, "source", "boek.exe", b"x")[0] == 400
    assert upload(base, "book", "../escape.t5b", t5b_bytes(tmp_path))[0] == 200  # path stripped
    assert (root / "sd" / "books" / "escape.t5b").exists()
    assert not (root / "sd" / "escape.t5b").exists()
    assert upload(base, "nope", "x.t5b", b"")[0] == 400
    assert not list((root / "sd" / "books").glob("*.part"))


def test_full_card_is_refused_with_the_free_space(tmp_path):
    srv = make_server(tmp_path, CODE, port=0, fonts=False, card_mb=0.05)  # 52 KB card
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        data = info(base)
        assert data["total"] == int(0.05 * 1048576) and data["free"] == data["total"]
        status, body = upload(base, "book", "boek.t5b", t5b_bytes(tmp_path))
        assert status == 200
        free = json.loads(body)["free"]
        assert free == info(base)["free"] < data["total"]
        status, body = upload(base, "source", "boek.epub", bytes(free + 1))
        assert status == 507
        assert json.loads(body) == {"error": "not enough space on the reader", "free": free}
        assert not (tmp_path / "sd" / "books" / ".src" / "boek.epub").exists()
        status, body = upload(base, "book", "x" * 61 + ".t5b", t5b_bytes(tmp_path))
        assert status == 400 and b"too long" in body
    finally:
        srv.shutdown()


def test_a_reader_without_update_slot_refuses_firmware(tmp_path):
    """FireBeetle 7.5" without a card: books in the flash, one app slot (transfer.cpp
    hasUpdateSlot()). The page reads "ota" and says to update over USB."""
    srv = make_server(tmp_path, CODE, port=0, fonts=False, ota=False)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        assert info(base)["ota"] is False
        status, body = post_file(f"{base}/api/firmware?k={CODE}", "x-ota.bin", b"\xe9" * 64)
        assert status == 400 and b"over USB" in body
        assert not (tmp_path / "firmware").exists()
    finally:
        srv.shutdown()


def test_screen_is_reported_and_enforced(tmp_path):
    srv = make_server(tmp_path, CODE, port=0, fonts=False, screen="4.7in")
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        assert info(base)["screen"] == {
            "id": "4.7in", "width": 540, "height": 960, "statusBar": 28, "size": 28, "margin": 24,
        }  # fmt: skip
        assert upload(base, "book", "klein.t5b", t5b_bytes(tmp_path))[0] == 400
        assert upload(base, "book", "groot.t5b", t5b_bytes(tmp_path, w=540, h=960))[0] == 200
    finally:
        srv.shutdown()


def test_a_board_that_turns_takes_books_for_both_screens(tmp_path):
    """The 7.5": portrait and landscape (Settings -> Orientation). A book is made for
    one of them; /api/info names it, the page marks the other orientation's books."""
    for screen, other, turned in (
        ("7.5in", (800, 480), False),
        ("7.5in-landscape", (480, 800), True),
    ):
        root = tmp_path / screen
        srv = make_server(root, CODE, port=0, fonts=False, screen=screen)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{srv.server_address[1]}"
        try:
            data = info(base)
            assert (data["board"], data["screen"]["id"]) == ("firebeetle-75", screen)
            own = (data["screen"]["width"], data["screen"]["height"])
            assert upload(base, "book", "eigen.t5b", t5b_bytes(root, "Eigen", *own))[0] == 200
            assert upload(base, "book", "ander.t5b", t5b_bytes(root, "Ander", *other))[0] == 200
            assert upload(base, "book", "t5.t5b", t5b_bytes(root, "T5"))[0] == 400
            got = {b["title"]: b["screen"] for b in info(base)["books"]}
            other_id = "7.5in" if turned else "7.5in-landscape"
            assert got == {"Eigen": screen, "Ander": other_id}

            _, body = call(f"{base}/api/settings?k={CODE}")
            flip = {s["key"]: s for s in json.loads(body)["settings"]}["flip"]
            assert flip["label"] == "Orientation"
            assert len(flip["options"]) == 4 and flip["value"] == (2 if turned else 0)

            # a full-screen picture: same bytes either way, so a folder per orientation
            assert upload(base, "sleep", "p.bin", bytes(60 * 800))[0] == 200
            folder = root / "sd" / "sleep" / ("7.5in-landscape" if turned else "")
            assert (folder / "p.bin").exists()
            assert info(base)["pictures"] == ["p.bin"]
        finally:
            srv.shutdown()


def test_default_screen_is_the_t5_213(server):
    base, _ = server
    assert info(base)["screen"]["id"] == "t5-213"
    assert (info(base)["screen"]["width"], info(base)["screen"]["height"]) == (250, 122)


@pytest.mark.parametrize(
    ("name", "ok"),
    [("boek.t5b", True), ("Mijn boek (2).T5B", True), (".t5b", False), (".hidden.t5b", False),
     ("a/b.t5b", False), ("a\\b.t5b", False), ("b.epub", False), ("x" * 61 + ".t5b", False)],
)  # fmt: skip
def test_safe_names_match_firmware_rules(name, ok):
    assert is_safe_name(name, (".t5b",)) is ok


def post(base, path, **fields):
    from urllib.parse import urlencode

    body = urlencode(fields).encode()
    return call(f"{base}{path}?k={CODE}", "POST", body,
                {"Content-Type": "application/x-www-form-urlencoded"})  # fmt: skip


def test_folders_marks_position_and_pages(server, tmp_path):
    base, root = server
    assert upload(base, "book", "boek.t5b", t5b_bytes(tmp_path, title="Een"))[0] == 200
    assert post(base, "/api/move", file="boek.t5b", folder="Klassiek")[0] == 200
    (book,) = info(base)["books"]
    assert (book["file"], book["folder"]) == ("Klassiek/boek.t5b", "Klassiek")
    # a second upload of the same name replaces it in its folder
    assert upload(base, "book", "boek.t5b", t5b_bytes(tmp_path, title="Een"))[0] == 200
    assert [b["file"] for b in info(base)["books"]] == ["Klassiek/boek.t5b"]
    assert post(base, "/api/move", file="../boek.t5b", folder="x")[0] == 400

    assert json.loads(post(base, "/api/marks", file="Klassiek/boek.t5b", page="1")[1]) == {
        "pages": [1]
    }
    assert post(base, "/api/marks", file="Klassiek/boek.t5b", page="9")[0] == 400
    _, body = call(f"{base}/api/marks?file=Klassiek/boek.t5b&k={CODE}")
    assert json.loads(body)["pages"] == [1]
    assert info(base)["books"][0]["marks"] == 1

    assert post(base, "/api/position", file="Klassiek/boek.t5b", page="1")[0] == 200
    assert info(base)["books"][0]["position"] == 1
    status, page = call(f"{base}/api/page?file=Klassiek/boek.t5b&n=0&k={CODE}")
    # sent as stored, "Content-Encoding: deflate" (browsers inflate it; urllib doesn't)
    assert (status, len(zlib.decompress(page))) == (200, 32 * 122)

    # moving back to the root removes the empty folder
    assert post(base, "/api/move", file="Klassiek/boek.t5b", folder="")[0] == 200
    assert not (root / "sd" / "books" / "Klassiek").exists()
    assert info(base)["books"][0]["position"] == 1  # the position moved along


def test_settings_name_wifi_time_pictures_reset(server, tmp_path):
    base, _ = server
    _, body = call(f"{base}/api/settings?k={CODE}")
    settings = {s["key"]: s for s in json.loads(body)["settings"]}
    assert settings["language"]["options"] == ["English", "Nederlands"]
    assert post(base, "/api/settings", key="language", value="1")[0] == 200
    assert info(base)["lang"] == "nl"
    assert post(base, "/api/settings", key="language", value="7")[0] == 400

    assert post(base, "/api/name", name="Davids reader")[0] == 200
    assert info(base)["name"] == "Davids reader"
    assert post(base, "/api/wifi", ssid="Thuis", password="geheim123")[0] == 200
    assert info(base)["homeWifi"] == "Thuis"
    assert "geheim123" not in json.dumps(info(base))  # only the backup asks for it
    assert json.loads(call(f"{base}/api/wifi?k={CODE}")[1]) == {
        "ssid": "Thuis",
        "password": "geheim123",
    }
    assert call(f"{base}/api/wifi?k=0000")[0] == 403
    assert call(f"{base}/api/wifi?k={CODE}", "DELETE")[0] == 200
    assert info(base)["homeWifi"] == ""
    assert json.loads(call(f"{base}/api/wifi?k={CODE}")[1]) == {"ssid": "", "password": ""}

    assert post(base, "/api/time", epoch="1760000000", tz="7200")[0] == 200
    assert info(base)["stats"]["clock"] is True
    assert post(base, "/api/time", epoch="12", tz="0")[0] == 400

    assert upload(base, "sleep", "a.bin", bytes(32 * 122))[0] == 200
    assert upload(base, "sleep", "b.bin", bytes(100))[0] == 400
    assert upload(base, "sleep", "c.bin", bytes(16 * 122))[0] == 200  # square, beside the book
    assert info(base)["pictures"] == ["a.bin", "c.bin"]
    for name in ("a.bin", "c.bin"):
        assert call(f"{base}/api/picture?name={name}&k={CODE}", "DELETE")[0] == 200

    assert upload(base, "book", "boek.t5b", t5b_bytes(tmp_path))[0] == 200
    assert post(base, "/api/reset")[0] == 400
    assert post(base, "/api/reset", confirm="erase")[0] == 200
    data = info(base)
    assert (data["books"], data["name"], data["lang"]) == ([], "", "en")


def test_book_server_address(server):
    base, _ = server
    assert info(base)["bookServer"] == ""
    assert post(base, "/api/bookserver", address=" http://192.168.68.101:8484/ ")[0] == 200
    assert info(base)["bookServer"] == "http://192.168.68.101:8484/"
    status, body = post(base, "/api/bookserver", address="https://ha.example.org")
    assert status == 400 and "8484" in json.loads(body)["error"]
    assert call(f"{base}/api/bookserver?k={CODE}", "DELETE")[0] == 200
    assert info(base)["bookServer"] == ""


def test_mqtt_broker_and_parts(server, tmp_path):
    base, root = server
    assert (info(base)["mqttBroker"], info(base)["mqttUser"]) == ("", "")
    assert (
        post(base, "/api/mqtt", broker=" homeassistant.local ", user="t5", password="geheim")[0]
        == 200
    )
    assert (info(base)["mqttBroker"], info(base)["mqttUser"]) == ("homeassistant.local", "t5")
    assert "geheim" not in json.dumps(info(base))  # only the backup asks for it
    assert json.loads(call(f"{base}/api/mqtt?k={CODE}")[1]) == {
        "broker": "homeassistant.local",
        "user": "t5",
        "password": "geheim",
    }
    status, body = post(base, "/api/mqtt", broker="mqtts://ha:8883")
    assert status == 400 and "1883" in json.loads(body)["error"]
    assert call(f"{base}/api/mqtt?k=0000")[0] == 403
    assert call(f"{base}/api/mqtt?k={CODE}", "DELETE")[0] == 200
    assert json.loads(call(f"{base}/api/mqtt?k={CODE}")[1]) == {
        "broker": "",
        "user": "",
        "password": "",
    }

    # "Send a part": the upload, then where it lies in the whole book (2 of 300 pages)
    assert upload(base, "book", "deel.t5b", t5b_bytes(tmp_path))[0] == 200
    sync = root / "sd" / "books" / ".sync" / "deel.txt"
    starts = ",".join(str(i * 10) for i in range(20))
    assert (
        post(base, "/api/part", file="deel.t5b", first="150", whole="300", starts=starts)[0] == 200
    )
    lines = sync.read_text().splitlines()
    assert lines[0] == "part\t150\t300"
    assert lines[1].split("\t")[1:] == [str(i * 10) for i in range(16)]
    assert len(lines) == 3
    assert post(base, "/api/part", file="deel.t5b", first="299", whole="300")[0] == 400
    assert post(base, "/api/part", file="deel.t5b", first="0", whole="300", starts="5,2")[0] == 400
    assert post(base, "/api/part", file="nope.t5b", first="0", whole="300")[0] == 404
    # named without its folder (the reader chose it: where the book of that name is)
    assert post(base, "/api/move", file="deel.t5b", folder="Delen")[0] == 200
    assert post(base, "/api/part", file="deel.t5b", first="10", whole="300")[0] == 200
    assert sync.read_text().splitlines() == ["part\t10\t300"]
    assert post(base, "/api/move", file="Delen/deel.t5b", folder="")[0] == 200
    sync.write_text(sync.read_text() + "synced\t3\t160\t300\n")  # the reader's own lines
    assert upload(base, "book", "deel.t5b", t5b_bytes(tmp_path))[0] == 200  # whole again
    assert sync.read_text() == "synced\t3\t160\t300\n"
    assert call(f"{base}/api/book?file=deel.t5b&k={CODE}", "DELETE")[0] == 200
    assert not sync.exists()


@pytest.mark.parametrize(("text", "parsed"), [
    ("192.168.1.10", ("192.168.1.10", 1883)),
    (" homeassistant.local:1884 ", ("homeassistant.local", 1884)),
    ("MQTT://core-mosquitto:1883/", ("core-mosquitto", 1883)),
    *((bad, None) for bad in ("mqtts://host", "http://host", "", ":1883", "host:0", "host:65536",
                              "host:18x3", "host/topic", "user@host")),
])  # fmt: skip
def test_mqtt_brokers_match_the_firmware(text, parsed):
    # the same cases as test_sync_parse_broker in firmware/test/test_core/test_main.cpp
    from bookprep.devserver import parse_broker

    assert parse_broker(text) == parsed


@pytest.mark.parametrize(("text", "parsed"), [
    ("192.168.68.101", ("192.168.68.101", 8484, "")),  # no scheme: the add-on's port
    (" http://192.168.68.101:8484/ ", ("192.168.68.101", 8484, "")),
    ("HTTP://homeassistant.local/t5//", ("homeassistant.local", 80, "/t5")),
    ("nas:9000", ("nas", 9000, "")),
    *((bad, None) for bad in ("", "https://host", "ftp://host", "http://", ":8484", "host:",
                              "host:0", "host:65536", "host:80x", "ho st", "host?x=1",
                              "http://host/a b", "host/p?q", "http://h\N{LATIN SMALL LETTER E WITH ACUTE}st")),
])  # fmt: skip
def test_book_server_addresses_match_the_firmware(text, parsed):
    # the same cases as test_catalog_address in firmware/test/test_core/test_main.cpp
    from bookprep.devserver import parse_book_server

    assert parse_book_server(text) == parsed
