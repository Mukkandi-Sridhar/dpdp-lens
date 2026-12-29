"""Fetch a privacy policy and keep a reproducible snapshot.

Every fetched document is stored as <snapshot_dir>/<sha256>.<ext> with a JSON
sidecar (url, final_url, status, fetched_at, sha256, content_type), so any
audit result can be traced to the exact bytes that were read.
"""

from __future__ import annotations

import hashlib
import io
import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

import httpx
from bs4.dammit import EncodingDetector

USER_AGENT = "Mozilla/5.0 (compatible; dpdp-lens/0.1; +research privacy-notice audit)"
MAX_BYTES = 15_000_000      # a policy is never this large; stop instead of filling the memory
MIN_PDF_CHARS = 500         # less text than this means that the PDF holds pictures of pages


def decode(data: bytes) -> str:
    """Bytes to text. Almost every page is UTF-8. For the rest, use the encoding that the page itself names, because
    a wrong guess turns "don't" into broken letters and the quote check would then fail."""
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16", errors="replace")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        named = EncodingDetector.find_declared_encoding(data, is_html=True) or "utf-8"
        if named.lower() in ("iso-8859-1", "latin-1", "ascii"):
            named = "windows-1252"          # what browsers do; it also knows the curly quotes
        try:
            return data.decode(named, errors="replace")
        except LookupError:
            return data.decode("utf-8", errors="replace")


def pdf_text(data: bytes) -> str:
    """The text of a PDF, with an empty line between pages."""
    from pypdf import PdfReader
    try:
        text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(data)).pages)
    except Exception as error:      # pypdf raises many kinds of errors for damaged or locked files
        raise ValueError("This PDF cannot be opened. It may be damaged or locked with a password.") from error
    if len(text.strip()) < MIN_PDF_CHARS:
        raise ValueError("This PDF has almost no text. It may be a scan, that is, pictures of pages.")
    return text


@dataclass
class Snapshot:
    """A saved copy of a web page and where it came from."""
    source: str            # URL or local path given by the user
    final_url: str | None
    status: int | None
    fetched_at: str
    sha256: str
    content_type: str      # "html" | "text"
    path: str              # where the bytes are stored
    rendered: bool = False # True if the HTML came from headless Chrome (JavaScript pages)

    def read_text(self) -> str:
        data = Path(self.path).read_bytes()
        return pdf_text(data) if self.path.endswith(".pdf") else decode(data)


def _store(data: bytes, ext: str, meta: dict, snapshot_dir: Path) -> Snapshot:
    """Save the page under its SHA-256 fingerprint. If one letter changes, the fingerprint changes."""
    snapshot_dir.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(data).hexdigest()
    path = snapshot_dir / f"{digest}.{ext}"
    path.write_bytes(data)
    snap = Snapshot(sha256=digest, path=str(path), **meta)
    (snapshot_dir / f"{digest}.json").write_text(json.dumps(asdict(snap), indent=2))
    return snap


def _kind(content_type: str, name: str) -> str:
    """Is it a web page (html) or plain text?"""
    if "html" in content_type or name.lower().endswith((".html", ".htm")):
        return "html"
    return "text"


def fetch(source: str, snapshot_dir: str | Path = "data/snapshots", timeout: float = 30.0) -> Snapshot:
    """Download one policy and save it.

    source: an http(s) URL, or a path to a local .html, .txt or .pdf file."""
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    snapshot_dir = Path(snapshot_dir)

    if not source.startswith(("http://", "https://")):
        p = Path(source)
        data = p.read_bytes()
        if data.startswith(b"%PDF"):
            pdf_text(data)              # stop now if it has no readable text
            return _store(data, "pdf", dict(source=source, final_url=None, status=None, fetched_at=now,
                                            content_type="text"), snapshot_dir)
        kind = _kind("", p.name)
        return _store(data, kind, dict(source=source, final_url=None, status=None,
                                       fetched_at=now, content_type=kind), snapshot_dir)

    with httpx.Client(follow_redirects=True, timeout=timeout,
                      headers={"User-Agent": USER_AGENT, "Accept-Language": "en-IN,en;q=0.9"}) as client:
        with client.stream("GET", source) as resp:
            resp.raise_for_status()
            data = b""
            for part in resp.iter_bytes():
                data += part
                if len(data) > MAX_BYTES:
                    raise ValueError("The page is too large to be a privacy policy.")
    ctype = resp.headers.get("content-type", "").lower()
    if data.startswith(b"%PDF"):
        pdf_text(data)                  # stop now if it has no readable text
        return _store(data, "pdf", dict(source=source, final_url=str(resp.url), status=resp.status_code,
                                        fetched_at=now, content_type="text"), snapshot_dir)
    if ctype.startswith(("image/", "video/", "audio/", "application/zip")):
        raise ValueError(f"The link opens a file of type {ctype.split(';')[0]}, not a page with text.")
    kind = _kind(ctype, str(resp.url))
    return _store(data, kind, dict(source=source, final_url=str(resp.url), status=resp.status_code,
                                           fetched_at=now, content_type=kind), snapshot_dir)


def fetch_rendered(url: str, snapshot_dir: str | Path = "data/snapshots") -> Snapshot:
    """Like fetch(), but runs the page's JavaScript in headless Chrome first."""
    from .render import render
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    html = render(url)
    return _store(html.encode("utf-8"), "html", dict(source=url, final_url=url, status=None, fetched_at=now,
                                                    content_type="html", rendered=True), Path(snapshot_dir))
