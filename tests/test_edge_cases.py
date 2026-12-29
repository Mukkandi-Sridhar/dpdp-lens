"""Difficult inputs: other encodings, PDFs, pasted text, other languages, broken websites. No key, no internet."""
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest


from dpdp_lens.cli import main
from dpdp_lens.fetch import decode, fetch, pdf_text
from dpdp_lens.intake import explain, open_policy, open_text
from dpdp_lens.quick import quick_check
from dpdp_lens.segment import full_text, segment

LINES = ["Privacy Policy", "We collect your name, phone number and delivery address when you place an order.",
         "Your Rights", "You can ask us to delete your personal data. We will answer within 30 days.",
         "Residents of the European Economic Area", "If you live in the EEA, you have the right to data portability.",
         "Security", "We don't sell your data, and we use security measures such as encryption to protect it.",
         "Contact", "For any complaint, write to our Grievance Officer at the address given in the app.",
         "Changes", "We may change this privacy policy when the law or our service changes. We will show the new version in the app before it applies to you."]


def make_pdf(lines):
    """A small, valid PDF with one page."""
    text = " ".join(f"({line}) Tj T*" for line in lines)
    stream = f"BT /F1 10 Tf 14 TL 40 800 Td {text} ET".encode()
    objects = [b"<</Type/Catalog/Pages 2 0 R>>", b"<</Type/Pages/Kids[3 0 R]/Count 1>>",
               b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 900 842]/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>",
               b"<</Length %d>>\nstream\n%s\nendstream" % (len(stream), stream),
               b"<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>"]
    out, places = b"%PDF-1.4\n", []
    for number, obj in enumerate(objects, 1):
        places.append(len(out))
        out += b"%d 0 obj\n%s\nendobj\n" % (number, obj)
    table = b"".join(b"%010d 00000 n \n" % p for p in places)
    return out + b"xref\n0 6\n0000000000 65535 f \n%strailer\n<</Size 6/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF" % (table, len(out))


@pytest.mark.parametrize("data", [
    "We don’t sell data".encode("utf-8"), "We don’t sell data".encode("utf-8-sig"), "We don’t sell data".encode("utf-16"),
    b"<meta charset=iso-8859-1>" + "We don’t sell data".encode("windows-1252")])
def test_text_is_read_in_the_right_encoding(data):
    assert decode(data).endswith("We don’t sell data")


@pytest.mark.parametrize("break_", ["\n", "\r\n", "\n\n", "\r\n\r\n"])
def test_pasted_text_keeps_its_headings(break_):
    paragraphs = segment(break_.join(LINES), "text")
    by_heading = {p.heading_path[-1]: p.text for p in paragraphs}
    assert by_heading["Your Rights"] == LINES[3]
    assert by_heading["Residents of the European Economic Area"] == LINES[5]


def test_wrapped_lines_are_joined():
    text = ("We collect your name and your phone number when\nyou place an order, and we keep them as long as\n"
            "the law asks us to keep them. We do not sell\nthem to anybody.")
    assert [p.text for p in segment(text, "text")] == [text.replace("\n", " ")]


def test_short_lines_are_not_lost():
    paragraphs = segment("What we collect\n\nYour name\n\nPhone number\n\nWe use these to deliver your order.", "text")
    everything = " ".join(p.section + " " + p.text for p in paragraphs)
    assert all(part in everything for part in ("What we collect", "Your name", "Phone number", "deliver"))


def test_pdf_policy(tmp_path):
    (tmp_path / "policy.pdf").write_bytes(make_pdf(LINES))
    snapshot, paragraphs = open_policy(str(tmp_path / "policy.pdf"), str(tmp_path / "s"))
    assert snapshot.path.endswith(".pdf") and LINES[3] in full_text(paragraphs)


@pytest.mark.parametrize("data,message", [(b"%PDF-1.4\nbroken", "cannot be opened"), (make_pdf(["Hi"]), "almost no text")])
def test_unreadable_pdf_is_explained(data, message):
    with pytest.raises(ValueError, match=message):
        pdf_text(data)


@pytest.mark.parametrize("text,message", [
    ("", "Too little text"), ("We collect your data.", "Too little text"),
    ("\n\n".join(f"हम आपका नाम और फोन नंबर एकत्र करते हैं, संख्या {i}।" for i in range(40)), "not in English"),
    ("\n\n".join(f"Shoe number {i} is on sale today, only for members of the shop." for i in range(40)), "does not look like")])
def test_texts_that_cannot_be_checked_are_refused(text, message):
    with pytest.raises(ValueError, match=message):
        open_text(text)


@pytest.fixture
def site():
    """A small website with good and bad pages."""
    pages = {"/ok": (200, "text/html", ("".join(f"<p>{line}</p>" for line in LINES)).encode()),
             "/pdf": (200, "application/octet-stream", make_pdf(LINES)), "/missing": (404, "text/html", b""),
             "/blocked": (403, "text/html", b""), "/picture": (200, "image/png", b"\x89PNG"),
             "/huge": (200, "text/html", b"a" * 16_000_000)}

    class Site(BaseHTTPRequestHandler):
        def do_GET(self):
            code, kind, body = pages.get(self.path, (302, "text/html", b""))
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            if code == 302:
                self.send_header("Location", self.path)      # sends the visitor round in circles
            self.end_headers()
            try:
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):
                pass

        def log_message(self, *args):
            pass
    server = ThreadingHTTPServer(("127.0.0.1", 0), Site)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()
    server.server_close()


@pytest.mark.parametrize("path,message", [
    ("/missing", "not found"), ("/blocked", "refused to open"), ("/picture", "image/png"), ("/huge", "too large"),
    ("/circle", "could not be reached")])
def test_bad_pages_are_explained(site, tmp_path, path, message):
    with pytest.raises(Exception) as error:
        fetch(site + path, tmp_path)
    assert message in explain(error.value)


def test_pages_and_pdfs_are_opened_from_the_web(site, tmp_path):
    for path in ("/ok", "/pdf"):
        _, paragraphs = open_policy(site + path, str(tmp_path), "never")
        assert "Grievance Officer" in full_text(paragraphs)


def test_missing_chrome_is_not_fatal(site, tmp_path, monkeypatch):
    def no_chrome(url):
        raise RuntimeError("No Chrome")
    monkeypatch.setattr("dpdp_lens.render.render", no_chrome)
    assert open_policy(site + "/ok", str(tmp_path))[1]        # a short page, so the program tries Chrome first


def test_quick_check(paragraphs):
    items = {i.id: i for i in quick_check(paragraphs)}
    assert len(items) == 22
    assert items["G1"].found and "Grievance Officer" in items["G1"].sentence
    assert items["R3"].foreign_only                           # erasure is offered only to EEA residents
    assert not items["N5"].found
    assert not items["T1"].found and "2022" in items["T1"].sentence


def test_command_line_shows_a_message_and_not_a_traceback(capsys, tmp_path):
    assert main(["quick", str(tmp_path / "nothing.html")]) == 1
    assert "The file was not found" in capsys.readouterr().err
    (tmp_path / "apps.csv").write_text("name\nx\n")
    assert main(["batch", str(tmp_path / "apps.csv"), "--out", str(tmp_path), "--cache", str(tmp_path / "c")]) == 1
    assert "columns app_id and url" in capsys.readouterr().err


@pytest.mark.parametrize("answer", [
    {}, {"verdict": None, "evidence": None}, {"verdict": ["present"]}, {"verdict": "present", "evidence": "a text"},
    {"verdict": "present", "evidence": [None, 5, {"quote": 5}]}, {"_parse_error": "not JSON"}])
def test_strange_ai_answers_become_unclear(answer, paragraphs, fake_llm):
    from dpdp_lens.audit import audit_paragraphs
    llm = fake_llm()
    llm.chat_json = lambda *args, **kwargs: dict(answer)
    result = audit_paragraphs(paragraphs, llm)
    assert {i.verdict for i in result.items if i.id not in ("T1", "S1")} == {"unclear"}
