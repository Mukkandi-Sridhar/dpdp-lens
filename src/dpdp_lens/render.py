"""Render JavaScript-built pages with a local headless Chrome/Chromium.

Some policies (single-page apps) send an almost empty HTML shell and build the
text in the browser. For those, `render(url)` runs Chrome headless with
--dump-dom and returns the HTML after scripts ran. No extra Python package is
needed; it uses whichever Chrome or Chromium is installed.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile

_CANDIDATES = [
    os.environ.get("DPDP_LENS_CHROME", ""),
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome",
]


def find_chrome() -> str | None:
    """Path of an installed Chrome or Chromium, or None."""
    for c in _CANDIDATES:
        if not c:
            continue
        if os.path.isabs(c) and os.path.exists(c):
            return c
        found = shutil.which(c)
        if found:
            return found
    return None


def render(url: str, timeout: int = 60, budget_ms: int = 8000) -> str:
    """Open the page in Chrome without a window, let its scripts run, and return the finished HTML."""
    chrome = find_chrome()
    if chrome is None:
        raise RuntimeError("No Chrome/Chromium found; set DPDP_LENS_CHROME to its path")
    with tempfile.TemporaryDirectory() as profile:
        cmd = [chrome, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
               f"--user-data-dir={profile}", f"--virtual-time-budget={budget_ms}", "--dump-dom", url]
        proc = subprocess.run(cmd, capture_output=True, timeout=timeout)
    if proc.returncode != 0 or not proc.stdout.strip():
        raise RuntimeError(f"Chrome render failed ({proc.returncode}): {proc.stderr.decode()[:200]}")
    return proc.stdout.decode("utf-8", errors="replace")
