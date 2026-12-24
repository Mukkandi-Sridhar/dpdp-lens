"""Fetch a privacy policy and keep a reproducible snapshot.

Every fetched document is stored as <snapshot_dir>/<sha256>.<ext> with a JSON
sidecar (url, final_url, status, fetched_at, sha256, content_type), so any
audit result can be traced to the exact bytes that were read.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

import httpx

USER_AGENT = "Mozilla/5.0 (compatible; dpdp-lens/0.1; +research privacy-notice audit)"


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
        return Path(self.path).read_text(encoding="utf-8", errors="replace")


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

    source: an http(s) URL, or a path to a local .html/.htm/.txt file."""
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    snapshot_dir = Path(snapshot_dir)

    if not source.startswith(("http://", "https://")):
        p = Path(source)
        data = p.read_bytes()
        kind = _kind("", p.name)
        return _store(data, kind, dict(source=source, final_url=None, status=None,
                                       fetched_at=now, content_type=kind), snapshot_dir)

    with httpx.Client(follow_redirects=True, timeout=timeout,
                      headers={"User-Agent": USER_AGENT, "Accept-Language": "en-IN,en;q=0.9"}) as client:
        resp = client.get(source)
    resp.raise_for_status()
    ctype = resp.headers.get("content-type", "")
    if "pdf" in ctype:
        raise ValueError(f"{source} is a PDF; PDF policies are not supported yet")
    kind = _kind(ctype, str(resp.url))
    return _store(resp.content, kind, dict(source=source, final_url=str(resp.url), status=resp.status_code,
                                           fetched_at=now, content_type=kind), snapshot_dir)


def fetch_rendered(url: str, snapshot_dir: str | Path = "data/snapshots") -> Snapshot:
    """Like fetch(), but runs the page's JavaScript in headless Chrome first."""
    from .render import render
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    html = render(url)
    return _store(html.encode("utf-8"), "html", dict(source=url, final_url=url, status=None, fetched_at=now,
                                                    content_type="html", rendered=True), Path(snapshot_dir))
