"""Summarise one audit run: how many "the policy covers this" claims of the AI had real proof?

This needs no human labels. It does NOT measure accuracy; it measures how often the AI's own proof failed our checks.

Run: python scripts/summarise_run.py data/runs/dev/results.jsonl
"""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
MET = {"present", "partial"}                       # verdicts that say "the policy covers this"
REASONS = {"unverified_evidence": "no_real_quote",  # flag set by verify.py -> name used in the summary
           "off_topic_evidence": "quote_off_topic",
           "foreign_scope_only": "foreign_only"}


def main() -> None:
    """Count the AI's claims, and why some were rejected."""
    path = Path(sys.argv[1])
    records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    claims, outcome = 0, Counter()
    by_item = defaultdict(Counter)                 # requirement id -> counts
    answers = Counter()
    final_verdicts = defaultdict(Counter)          # requirement id -> verdicts after the checks
    sectors = defaultdict(list)                    # sector -> readiness scores of its policies

    for record in records:
        sectors[record["sector"]].append(record["summary"]["readiness_score"])
        for item in record["result"]["items"]:
            final_verdicts[item["id"]][item["verdict"]] += 1
            if not item["model_verdicts"]:
                continue                           # T1 and S1 are decided by code, not by the AI
            ai_said, final = item["model_verdicts"][0], item["verdict"]
            answers[ai_said] += 1
            row = by_item[item["id"]]
            row["ai_said_met"] += ai_said in MET
            row["kept"] += final in MET
            if ai_said in MET:
                claims += 1
                reason = next((name for flag, name in REASONS.items() if flag in item["flags"]), "kept")
                outcome[reason] += 1

    summary = {"policies": len(records), "ai_answers": sum(answers.values()), "ai_verdicts": dict(answers),
               "ai_said_met": claims, "outcome": dict(outcome),
               "rejected_percent": round(100 * (claims - outcome["kept"]) / claims, 1) if claims else None,
               "model": records[0]["result"]["model"], "checklist": records[0]["result"]["checklist_version"],
               "final_verdicts": {k: dict(v) for k, v in final_verdicts.items()},
               "readiness_by_sector": {k: {"n": len(v), "mean": round(sum(v) / len(v), 3)} for k, v in sectors.items()},
               "by_requirement": {k: dict(v) for k, v in by_item.items()}}
    (DATA / f"audit_summary_{path.parent.name}.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps({k: v for k, v in summary.items() if k not in ("by_requirement", "final_verdicts")}, indent=2))
    print("\nID   AI said met   kept after checks")
    for rid, r in by_item.items():
        print(f"{rid:4} {r['ai_said_met']:6} {r['kept']:12}")


if __name__ == "__main__":
    main()
