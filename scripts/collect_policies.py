"""Fetch and snapshot every policy in data/apps.csv, and segment it. No AI call.

Writes data/corpus.csv: one row per app with status, SHA-256, paragraph count and size. Failures are recorded
with the reason, never dropped. Re-running skips apps already collected successfully.

Run: python scripts/collect_policies.py
"""
from __future__ import annotations

import csv
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from dpdp_lens.audit import load_policy
from dpdp_lens.segment import full_text

DATA = Path(__file__).resolve().parent.parent / "data"
OUT = DATA / "corpus.csv"
FIELDS = ["app_id", "name", "sector", "url", "installs", "status", "reason", "rendered", "sha256", "fetched_at",
          "final_url", "n_paragraphs", "n_chars"]
TOPIC = re.compile(r"personal (?:data|information)|privacy", re.I)


def collect(app: dict) -> dict:
    """Download one policy and judge whether the page is really a privacy policy."""
    row = {**app, "status": "failed", "reason": ""}
    try:
        snap, paras = load_policy(app["url"], str(DATA / "snapshots"))
    except Exception as e:  # recorded, not hidden
        row["reason"] = f"{type(e).__name__}: {str(e).splitlines()[0][:120]}"
        return row
    text = full_text(paras)
    row.update(rendered=snap.rendered, sha256=snap.sha256, fetched_at=snap.fetched_at, final_url=snap.final_url,
               n_paragraphs=len(paras), n_chars=len(text))
    if len(paras) < 8 or len(text) < 3000:
        row["reason"] = "too little text"
    elif len(TOPIC.findall(text)) < 5:
        row["reason"] = "page does not look like a privacy policy"
    else:
        row["status"] = "ok"
    return row


def main() -> None:
    """Collect all policies, six at a time, and write data/corpus.csv."""
    apps = list(csv.DictReader(open(DATA / "apps.csv")))
    done = {}
    if OUT.exists():
        done = {r["app_id"]: r for r in csv.DictReader(open(OUT)) if r["status"] == "ok"}
    with ThreadPoolExecutor(6) as ex:
        rows = list(ex.map(lambda a: {**done[a["app_id"]], **a} if a["app_id"] in done else collect(a), apps))
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        w.writerows(rows)
    ok = sum(r["status"] == "ok" for r in rows)
    print(f"{ok} of {len(rows)} policies collected")
    for r in rows:
        if r["status"] != "ok":
            print(f"  {r['sector']:18} {r['app_id']:45} {r['reason']} | {r['url']}")


if __name__ == "__main__":
    main()
