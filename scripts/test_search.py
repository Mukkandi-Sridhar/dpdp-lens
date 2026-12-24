"""Test of the search step: is the right paragraph among the 6 paragraphs shown to the AI?

If the search misses the paragraph, the AI cannot give the right answer, so this step is tested on its own.
The "right" paragraphs are those matched by the fixed patterns of scan_corpus.py (false matches found by reading are
left out). Only the keyword search is tested; the meaning search needs the AI service.

Limit: the patterns are also made of key words, so this test is a little kind to keyword search.

Run: python scripts/test_search.py
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

from scan_corpus import MENTIONS, rejected

from dpdp_lens.checklist import load_checklist
from dpdp_lens.retrieve import Retriever
from dpdp_lens.segment import segment

DATA = Path(__file__).resolve().parent.parent / "data"
SIZES = (1, 3, 6, 10)          # how many paragraphs we show
# requirement id -> pattern that marks the right paragraph
TOPICS = {"N3": "withdraw_consent", "N5": "board", "N6": "indian_language", "R3": "erase", "R4": "nominate",
          "G1": "grievance_officer", "D2": "breach_notice"}


def read_csv(path: Path) -> list[dict]:
    """Read a CSV file as a list of rows."""
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main() -> None:
    """Search every policy for every topic and count how often the right paragraph is found."""
    checklist, bad = load_checklist(), rejected()
    ids = {r["app_id"] for r in read_csv(DATA / "runs" / "scan" / "policies.csv")}
    found = {rid: {"cases": 0, **{f"top{k}": 0 for k in SIZES}} for rid in TOPICS}

    for app in read_csv(DATA / "corpus.csv"):
        if app["app_id"] not in ids:
            continue
        page = (DATA / "snapshots" / f"{app['sha256']}.html").read_text(encoding="utf-8", errors="replace")
        paragraphs = segment(page, "html")
        if len(paragraphs) <= max(SIZES):
            continue                               # nearly everything is shown to the AI, so there is nothing to test
        search = Retriever(paragraphs)
        for rid, topic in TOPICS.items():
            right = {p.id for p in paragraphs if MENTIONS[topic].search(p.text)}
            if not right or (app["app_id"], topic) in bad:
                continue
            found[rid]["cases"] += 1
            for k in SIZES:
                shown = search.search(checklist.get(rid), k)
                found[rid][f"top{k}"] += any(p.id in right for p in shown)     # at least one right paragraph shown

    total = {key: sum(r[key] for r in found.values()) for key in ("cases", *(f"top{k}" for k in SIZES))}
    (DATA / "search_summary.json").write_text(json.dumps({"by_requirement": found, "total": total}, indent=2))
    for rid, r in [*found.items(), ("All", total)]:
        print(f"{rid:4} cases {r['cases']:4}   " +
              "   ".join(f"top {k}: {r[f'top{k}']} ({100 * r[f'top{k}'] / r['cases']:.0f}%)" for k in SIZES))


if __name__ == "__main__":
    main()
