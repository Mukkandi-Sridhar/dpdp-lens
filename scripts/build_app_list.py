"""Build data/apps.csv from candidate package ids, using each app's Google Play (India) listing.

Keeps only ids that exist on Google Play India and whose listing links a privacy policy. The app name, install
count and privacy-policy URL are read from the listing, never typed by hand. Rejected ids go to
data/apps_rejected.csv with the reason.

Run: python scripts/build_app_list.py [--per-sector 15]
"""
from __future__ import annotations

import argparse
import csv
import html
import re
import time
from pathlib import Path

import httpx

DATA = Path(__file__).resolve().parent.parent / "data"
UNITS = {"K": 1e3, "M": 1e6, "B": 1e9, "": 1}


def parse_listing(page: str) -> dict:
    """Read the name, installs and privacy-policy link from a Google Play page."""
    name = re.search(r'<h1[^>]*>(?:<span[^>]*>)?(.*?)</', page, re.S)
    inst = re.search(r">([\d.,]+)([KMB]?)\+<", page)
    links = [html.unescape(u) for u in re.findall(r'<a[^>]+href="([^"]+)"[^>]*aria-label="Privacy Policy[^"]*"', page)]
    if not links:
        links = [html.unescape(m) for m in
                 re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(?:(?!</a>).)*?Privacy Policy(?:(?!</a>).)*?</a>', page, re.S | re.I)]
    links = [u for u in links if not re.match(r"https?://(policies|support|play|myactivity)\.google\.com", u)]
    return {"name": html.unescape(re.sub(r"<.*?>", "", name.group(1))).strip() if name else "",
            "installs": int(float(inst.group(1).replace(",", "")) * UNITS[inst.group(2)]) if inst else 0,
            "url": links[0] if links else ""}


def main() -> None:
    """Check every candidate app on Google Play and keep the most installed ones of each sector."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-sector", type=int, default=15)
    args = ap.parse_args()
    kept, rejected, seen = [], [], set()
    with httpx.Client(timeout=30, follow_redirects=True,
                      headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "en-IN"}) as c:
        for line in (DATA / "app_candidates.txt").read_text().splitlines():
            if not line.strip() or line.startswith("#"):
                continue
            sector, ids = line.split(":", 1)
            found = []
            for app_id in ids.split():
                if app_id in seen:
                    continue
                seen.add(app_id)
                try:
                    r = c.get("https://play.google.com/store/apps/details", params={"id": app_id, "hl": "en", "gl": "IN"})
                except httpx.HTTPError as e:
                    rejected.append((app_id, sector, f"network: {type(e).__name__}"))
                    continue
                time.sleep(0.4)
                if r.status_code != 200:
                    rejected.append((app_id, sector, f"listing HTTP {r.status_code}"))
                    continue
                info = parse_listing(r.text)
                if not info["url"]:
                    rejected.append((app_id, sector, "no privacy-policy link on listing"))
                    continue
                found.append({"app_id": app_id, "sector": sector, **info})
            found.sort(key=lambda a: -a["installs"])
            kept += found[:args.per_sector]
            rejected += [(a["app_id"], sector, "beyond per-sector limit") for a in found[args.per_sector:]]
            print(f"{sector}: {len(found)} valid, kept {min(len(found), args.per_sector)}", flush=True)
    with open(DATA / "apps.csv", "w", newline="") as f:
        w = csv.DictWriter(f, ["app_id", "name", "sector", "url", "installs"])
        w.writeheader()
        w.writerows(kept)
    with open(DATA / "apps_rejected.csv", "w", newline="") as f:
        csv.writer(f).writerows([("app_id", "sector", "reason"), *rejected])
    print(f"total kept {len(kept)}, rejected {len(rejected)}")


if __name__ == "__main__":
    main()
