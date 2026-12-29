"""The demo web page, the label checker and the simple version (no key, no internet)."""
import http.client
import importlib.util
import json
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlencode

import pytest
from openpyxl import Workbook

from dpdp_lens.segment import segment
from dpdp_lens.web import EXAMPLE, SAMPLES, Handler, quote_page

ROOT = Path(__file__).parent.parent


def load(path):
    """Import a script that is not part of the package."""
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def policy_text():
    """The example policy as pasted text."""
    return "\n\n".join(p.text for p in segment(EXAMPLE.read_text(encoding="utf-8")))


@pytest.fixture
def ask(tmp_path, fake_llm):
    """Start the page on a free port with a pretend AI and two saved reports, one of them kept for labelling."""
    run = tmp_path / "runs" / "all"
    run.mkdir(parents=True)
    records = [{"app_id": a, "name": a, "sector": "food"} for a in ("app.free", "app.hidden")]
    (run / "results.jsonl").write_text("\n".join(json.dumps(r) for r in records))
    for r in records:
        (run / f"{r['app_id']}.html").write_text(f"card of {r['app_id']}")
    (tmp_path / "labels").mkdir()
    (tmp_path / "labels" / "sample.csv").write_text("set,app_id\nmain,app.hidden\n")
    handler = type("TestHandler", (Handler,), {"data": tmp_path, "make_llm": fake_llm})
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    def send(method, path, form=None, headers=None):
        c = http.client.HTTPConnection("127.0.0.1", server.server_address[1], timeout=20)
        c.request(method, path, urlencode(form) if form else None, headers or {})
        r = c.getresponse()
        return r.status, r.read().decode()
    yield send
    server.shutdown()
    server.server_close()


@pytest.mark.parametrize("sample,answer", list(zip(SAMPLES, ["Accepted"] + ["Rejected"] * 4)))
def test_sample_quotes_give_the_expected_answer(sample, answer):
    assert f"<b>{answer}.</b>" in quote_page(sample[1], sample[2])


def test_one_word_is_not_proof():
    assert "<b>Rejected.</b>" in quote_page("N1", "data")


def test_text_from_the_visitor_is_not_run_as_code():
    assert "<script>" not in quote_page("D3", "</textarea><script>alert(1)</script>")


def test_pasted_policy_gives_a_report_card(ask):
    status, body = ask("POST", "/audit", {"text": policy_text()})
    assert status == 200 and "DPDP-Lens report card" in body


def test_only_web_addresses_are_accepted(ask):
    for url in (f"file://{EXAMPLE}", "http://[bad"):
        status, body = ask("POST", "/audit", {"url": url})
        assert status == 400 and "must start with http" in body


def test_reports_kept_for_labelling_are_hidden(ask):
    assert "app.hidden" not in ask("GET", "/saved")[1]
    assert ask("GET", "/saved/app.free") == (200, "card of app.free")
    assert ask("GET", "/saved/app.hidden")[0] == 404
    assert ask("GET", "/saved/../../labels/sample.csv")[0] == 404


def test_other_websites_cannot_use_the_page(ask):
    form = {"rid": "D3", "quote": "x"}
    assert ask("POST", "/quote", form, {"Origin": "https://evil.example"})[0] == 403
    assert ask("GET", "/", headers={"Host": "evil.example"})[0] == 403


def test_label_checker_finds_mistakes(tmp_path):
    book = Workbook()
    labels = book.active
    labels.title = "Labels"
    labels.append(["ID", "Question", "How", "Verdict", "Paragraph no.", "Proof", "Note"])
    labels.append(["N1", "", "", "present", "P001", "We collect your name.", None])     # good
    labels.append(["N2", "", "", "present", "P002", "We collect your name.", None])     # wrong paragraph
    labels.append(["N3", "", "", "partial", "P001", "We never collect anything.", None])  # not in the policy
    labels.append(["N4", "", "", None, None, None, None])                               # blank
    labels.append(["N5", "", "", "absent", None, None, None])                           # good
    policy = book.create_sheet("Policy")
    policy.append(["No.", "Section", "Text"])
    policy.append(["P001", "", "We collect your name. We keep it safe."])
    policy.append(["P002", "", "Contact us for help."])
    book.save(tmp_path / "app.xlsx")
    filled, total, problems = load(ROOT / "scripts" / "check_labels.py").check_sheet(tmp_path / "app.xlsx")
    assert (filled, total) == (4, 5)
    assert [p[:2] for p in problems] == ["N2", "N3", "N4"]


def test_simple_version(capsys):
    load(ROOT / "simple_version" / "simple_check.py").main()
    answers = [line for line in capsys.readouterr().out.splitlines() if line.startswith("Final answer")]
    assert ["PRESENT" in a for a in answers] == [True, False, False, False]


def test_quick_check_page_needs_no_ai(ask):
    status, body = ask("POST", "/audit", {"text": policy_text(), "mode": "quick"})
    assert status == 200 and "not a verdict" in body and "words not found" in body
