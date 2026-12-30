"""The demo web page. It runs only on your own computer (127.0.0.1). Start it with: dpdp-lens web

It has three parts:
  /        paste a link or a policy text; check it with AI (needs an API key) or without AI
  /quote   write any quote and see how our code checks it (no key, no AI)
  /saved   report cards of an earlier run, if there are any on this computer

Policies chosen for human labelling are not listed in /saved, so the person who labels does not see the AI's answers.
"""
from __future__ import annotations

import csv
import html
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from .audit import audit_paragraphs
from .checklist import load_checklist
from .fetch import Snapshot
from .intake import explain, open_policy, open_text
from .llm import LLM
from .quick import NOTE, quick_check, to_table
from .report import to_html
from .scope import tag_paragraphs
from .segment import Paragraph, segment
from .verify import check

EXAMPLE = Path(__file__).parent / "examples" / "example_policy.html"
MAX_POST = 3_000_000        # bytes; the longest policy we collected is far shorter

STYLE = """body{font:16px/1.55 system-ui,sans-serif;color:#1d1d1f;background:#fff;max-width:860px;margin:2rem auto;padding:0 1rem}
nav a{margin-right:1.2rem} h1{font-size:1.5rem;margin:1rem 0 .3rem} h2{font-size:1.1rem;margin-top:1.6rem}
label{display:block;font-weight:600;margin-top:1rem} input,select,textarea{font:inherit;width:100%;padding:.5rem;border:1px solid #888;border-radius:4px;box-sizing:border-box}
button{font:inherit;margin-top:1rem;padding:.5rem 1.2rem;background:#1a4f8b;color:#fff;border:0;border-radius:4px;cursor:pointer} button:disabled{background:#777}
button.second{background:#fff;color:#1a4f8b;border:1px solid #1a4f8b}
table{border-collapse:collapse;width:100%} td{overflow-wrap:anywhere} td:first-child{overflow-wrap:break-word} td,th{border:1px solid #ccc;padding:.4rem .6rem;text-align:left;vertical-align:top}
.box{border:1px solid #999;border-radius:4px;padding:.2rem 1rem;margin-top:1.2rem} .muted{color:#555;font-size:.9rem}"""

# Why an answer was not accepted, in plain words.
REASONS = {"unverified_evidence": "This quote is not in the policy, or it is only one word, or a number or a word like “not” is different.",
           "off_topic_evidence": "The sentence is real, but it is about another topic.",
           "foreign_scope_only": "The sentence is real, but it gives the right only to people in another country."}

# One click fills the form with each kind of quote.
SAMPLES = [("True quote", "D3", "We take reasonable security measures to protect your information."),
           ("Changed number", "R5", "We will respond within 7 days."),
           ("Invented sentence", "N5", "You may complain to the Data Protection Board of India."),
           ("Wrong topic", "D3", "We may share your information with delivery partners"),
           ("Only for foreigners", "R3", "you have the right to request erasure of your personal data")]


def page(title: str, body: str) -> str:
    """Put a page together."""
    return (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" '
            f'content="width=device-width, initial-scale=1"><title>{html.escape(title)} · DPDP-Lens</title>'
            f'<style>{STYLE}</style></head><body><nav><a href="/">Check a policy</a><a href="/quote">Test a quote</a>'
            f'<a href="/saved">Saved reports</a></nav><h1>{html.escape(title)}</h1>{body}</body></html>')


def home_page(error: str = "", url: str = "", text: str = "") -> str:
    """The form for a new audit."""
    message = f'<div class="box" role="alert"><p><b>Not done.</b> {html.escape(error)}</p></div>' if error else ""
    return page("Check a privacy policy", f"""
<p>DPDP-Lens reads a privacy policy and checks 23 points based on India's DPDP Act, 2023.</p>{message}
<form method="post" action="/audit" onsubmit="document.getElementById('wait').hidden=false">
<label for="url">Link to the privacy policy</label>
<input id="url" name="url" type="text" inputmode="url" placeholder="https://example.com/privacy" value="{html.escape(url)}">
<label for="text">Or paste the text of the policy</label>
<textarea id="text" name="text" rows="8">{html.escape(text)}</textarea>
<button name="mode" value="ai">Check with AI</button>
<button class="second" name="mode" value="quick">Quick check without AI</button>
<p id="wait" role="status" hidden>Reading the policy, please wait. The AI check can take a few minutes.</p></form>
<script>addEventListener("pageshow",()=>document.getElementById("wait").hidden=true)</script>
<p class="muted">The quick check looks for words, needs no key, and sends nothing to an AI service. For the AI check,
parts of the policy are sent to the AI service. The result is a readiness check of the text. It can be
wrong, its accuracy has not been measured, and it is not legal advice.</p>""")


def quote_page(rid: str = "", quote: str = "") -> str:
    """Check a quote written by the visitor against the example policy. This uses the real checks and no AI."""
    checklist = load_checklist()
    paragraphs = tag_paragraphs(segment(EXAMPLE.read_text(encoding="utf-8"), "html"))
    reqs = [r for r in checklist.requirements if r.method == "llm"]
    result = ""
    chosen = next((r for r in reqs if r.id == rid), None)
    if chosen and quote.strip():
        checked = check(chosen, {"verdict": "present", "evidence": [{"quote": quote}]}, paragraphs)
        reason = next((REASONS[f] for f in checked.flags if f in REASONS), "The quote is in the policy and fits the topic.")
        where = checked.evidence[0].paragraph_id
        result = (f'<div class="box" role="status"><p><b>{"Accepted" if checked.verdict == "present" else "Rejected"}.</b> '
                  f'{reason}</p><p class="muted">Final answer: {checked.verdict}. '
                  f'Found in: {where or "no paragraph"}.</p></div>')
    options = "".join(f'<option value="{r.id}"{" selected" if r.id == rid else ""}>{r.id}: {html.escape(r.title)}</option>'
                      for r in reqs)
    samples = "".join(f'<button type="button" onclick="r.value=\'{i}\';q.value=this.dataset.q;f.submit()" '
                      f'data-q="{html.escape(q)}">{name}</button> ' for name, i, q in SAMPLES)
    rows = "".join(f"<tr><td>{p.id}</td><td>{html.escape(p.section)}</td><td>{html.escape(p.text)}</td></tr>" for p in paragraphs)
    return page("Test a quote", f"""
<p>Suppose an AI says “present” and gives a quote as proof. Our code checks the quote. No AI is used on this page.</p>
<form id="f" method="post" action="/quote"><label for="r">Requirement</label><select id="r" name="rid">{options}</select>
<label for="q">Quote given as proof</label><textarea id="q" name="quote" rows="2">{html.escape(quote)}</textarea>
<button>Check this quote</button></form>{result}
<h2>Try an example</h2><p>{samples}</p>
<h2>The policy</h2><p class="muted">“Example Bites” is not a real company. We wrote this policy for testing.</p>
<table><tr><th>No.</th><th>Section</th><th>Text</th></tr>{rows}</table>""")


def saved_reports(data: Path) -> dict[str, dict]:
    """Report cards of the full run, without the policies that a person still has to label."""
    results, sample = data / "runs" / "all" / "results.jsonl", data / "labels" / "sample.csv"
    if not results.exists() or not sample.exists():
        return {}
    with open(sample, encoding="utf-8") as f:
        hidden = {row["app_id"] for row in csv.DictReader(f)}
    records = [json.loads(line) for line in results.read_text(encoding="utf-8").splitlines()]
    return {r["app_id"]: r for r in sorted(records, key=lambda r: r["name"]) if r["app_id"] not in hidden}


def saved_page(data: Path) -> str:
    """The list of saved report cards."""
    reports = saved_reports(data)
    if not reports:
        return page("Saved reports", "<p>There are no saved reports on this computer.</p>")
    rows = "".join(f'<tr><td><a href="/saved/{html.escape(a)}">{html.escape(r["name"])}</a></td>'
                   f'<td>{html.escape(r["sector"].replace("_", " "))}</td></tr>' for a, r in reports.items())
    return page("Saved reports", f"""<p>{len(reports)} policies, read by the AI in December 2026. A person has not checked
these answers. Policies chosen for human labelling are not listed.</p>
<table><tr><th>App</th><th>Sector</th></tr>{rows}</table>""")


def open_form(url: str, text: str, folder: str) -> tuple[Snapshot | None, list[Paragraph], str]:
    """Open the link or the pasted text of the form. Returns the saved page, its paragraphs and a name to show."""
    if not url:
        if not text:
            raise ValueError("Give a link, or paste the text of the policy.")
        return None, open_text(text), "Pasted text"
    if "://" not in url:
        url = f"https://{url}"
    # open_policy also opens files, so accept only web addresses here.
    try:
        good = urlsplit(url).scheme in ("http", "https")
    except ValueError:
        good = False
    if not good:
        raise ValueError("This is not a web link. It must start with http:// or https://")
    snapshot, paragraphs = open_policy(url, folder)
    return snapshot, paragraphs, url


def run_check(form: dict, data: Path, make_llm=LLM) -> str:
    """Check the policy of the form, with AI or without, and return the result page."""
    snapshot, paragraphs, name = open_form(form.get("url", ""), form.get("text", ""), str(data / "snapshots"))
    if form.get("mode") == "quick":
        items = quick_check(paragraphs, snapshot=snapshot)
        found = sum(i.found and not i.foreign_only for i in items)
        return page("Quick check", f'<p class="muted">{html.escape(name)}</p><div class="box"><p>{NOTE}</p></div>'
                    f"<p>Words found for <b>{found} of {len(items)}</b> points.</p>{to_table(items)}")
    card = to_html(audit_paragraphs(paragraphs, make_llm(), snapshot=snapshot, source=name))
    return card.replace("<body>", '<body><p><a href="/">Check another policy</a></p>', 1)


class Handler(BaseHTTPRequestHandler):
    """Answers the browser."""
    data = Path("data")
    make_llm = LLM

    def _send(self, body: str, status: int = 200) -> None:
        raw = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(raw)

    def _from_this_page(self) -> bool:
        """Refuse requests that another website sends through the visitor's browser; they could spend the API money."""
        port = self.server.server_address[1]
        hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        origin = self.headers.get("Origin")
        return self.headers.get("Host") in hosts and (origin is None or urlsplit(origin).netloc in hosts)

    def do_GET(self) -> None:
        path = urlsplit(self.path).path
        if not self._from_this_page():
            return self._send(page("Not allowed", ""), 403)
        if path == "/":
            return self._send(home_page())
        if path == "/quote":
            return self._send(quote_page())
        if path == "/saved":
            return self._send(saved_page(self.data))
        # The name must be in our own list, so no other file can be opened.
        app_id = path.removeprefix("/saved/")
        card = self.data / "runs" / "all" / f"{app_id}.html"
        if app_id in saved_reports(self.data) and card.exists():
            return self._send(card.read_text(encoding="utf-8"))
        self._send(page("Page not found", '<p><a href="/">Go to the first page</a></p>'), 404)

    def do_POST(self) -> None:
        if not self._from_this_page():
            return self._send(page("Not allowed", ""), 403)
        length = self.headers.get("Content-Length", "")
        if not length.isdigit() or int(length) > MAX_POST:
            self.close_connection = True
            return self._send(home_page("The text is too long."), 413)
        form = {k: v[0].strip() for k, v in parse_qs(self.rfile.read(int(length)).decode("utf-8", "replace")).items()}
        if self.path == "/quote":
            return self._send(quote_page(form.get("rid", ""), form.get("quote", "")))
        if self.path != "/audit":
            return self._send(page("Page not found", ""), 404)
        try:
            answer, code = run_check(form, self.data, type(self).make_llm), 200
        except Exception as error:      # show the reason on the page instead of a broken connection
            answer, code = home_page(explain(error), form.get("url", ""), form.get("text", "")), 400
        try:
            self._send(answer, code)
        except (BrokenPipeError, ConnectionResetError):
            pass                        # the visitor closed the page while waiting

    def log_message(self, *args) -> None:
        """Do not print every request; links and texts stay private."""


def serve(port: int = 8010) -> None:
    """Start the page. It cannot be reached from other computers."""
    try:
        server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    except OSError:
        sys.exit(f"Port {port} is in use. Try: dpdp-lens web --port {port + 1}")
    print(f"DPDP-Lens is open at http://127.0.0.1:{port}   (stop with Ctrl+C)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()
