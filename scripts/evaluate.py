"""Evaluate system runs against the human labels.

Run: python scripts/evaluate.py --labels data/labels/main --system lens=data/runs/v0.2/results.jsonl
     python scripts/evaluate.py --labels data/labels/main --keyword
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from openpyxl import load_workbook

from dpdp_lens.baselines import keyword_baseline
from dpdp_lens.checklist import load_checklist
from dpdp_lens.evaluate import evaluate, mcnemar
from dpdp_lens.segment import segment

DATA = Path(__file__).resolve().parent.parent / "data"


def read_labels(folder: Path) -> dict:
    """Read the human verdicts from the Excel sheets. Empty sheets are skipped."""
    labels = {}
    for path in sorted(folder.glob("*.xlsx")):
        rows = load_workbook(path, data_only=True)["Labels"].iter_rows(min_row=2, values_only=True)
        done = {r[0]: str(r[3]).strip() for r in rows if r[0] and r[3]}
        if done:
            labels[path.stem] = done
    return labels


def read_run(path: Path) -> dict:
    """Read the verdicts of one saved audit run."""
    out = {}
    for line in path.read_text().splitlines():
        r = json.loads(line)
        if r.get("status") == "ok":
            out[r["app_id"]] = {i["id"]: i["verdict"] for i in r["result"]["items"]}
    return out


def keyword_run(app_ids) -> dict:
    """Run the keyword baseline on the labelled policies."""
    corpus = {r["app_id"]: r for r in csv.DictReader(open(DATA / "corpus.csv")) if r["status"] == "ok"}
    cl, out = load_checklist(), {}
    for a in app_ids:
        raw = (DATA / "snapshots" / f"{corpus[a]['sha256']}.html").read_text(encoding="utf-8", errors="replace")
        out[a] = keyword_baseline(segment(raw, "html"), cl)
    return out


def main() -> None:
    """Compare every system with the human labels and print the results."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--labels", type=Path, required=True)
    ap.add_argument("--system", action="append", default=[], metavar="NAME=results.jsonl")
    ap.add_argument("--keyword", action="store_true", help="also run baseline B0")
    args = ap.parse_args()
    human = read_labels(args.labels)
    if not human:
        raise SystemExit(f"No filled labels in {args.labels}. Label the sheets first.")
    runs = {n: read_run(Path(p)) for n, p in (s.split("=", 1) for s in args.system)}
    if args.keyword:
        runs["B0_keyword"] = keyword_run(human)
    report = {"policies_labelled": len(human), "systems": {n: evaluate(human, r) for n, r in runs.items()}}
    names = list(runs)
    report["mcnemar"] = {f"{names[0]} vs {n}": mcnemar(human, runs[names[0]], runs[n]) for n in names[1:]}
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
