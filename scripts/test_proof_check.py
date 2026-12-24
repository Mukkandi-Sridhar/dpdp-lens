"""Stress test of the proof check: does it accept true quotes and reject false ones? No AI is used.

For each saved policy we take up to 20 real sentences and make five kinds of "quote":
  copied     the sentence exactly as written                       -> must be ACCEPTED
  typo       the same sentence with one letter missing             -> should be ACCEPTED (harmless copying slip)
  borrowed   a sentence that exists only in another company's policy -> must be REJECTED
  negated    "will" changed to "will not" (meaning reversed)       -> must be REJECTED
  number     a number changed, e.g. 30 days to 37 days             -> must be REJECTED

Run: python scripts/test_proof_check.py
"""
from __future__ import annotations

import csv
import json
import random
import re
from collections import Counter
from pathlib import Path

from dpdp_lens.segment import segment
from dpdp_lens.verify import locate_quote, normalise

DATA = Path(__file__).resolve().parent.parent / "data"
SHOULD_ACCEPT = {"copied": True, "typo": True, "borrowed": False, "negated": False, "number": False}
PER_POLICY = 20


def read_csv(path: Path) -> list[dict]:
    """Read a CSV file as a list of rows."""
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def sentences(paragraphs) -> list[str]:
    """Sentences of a normal length for a quote (60 to 300 letters)."""
    found = [s.strip() for p in paragraphs for s in re.split(r"(?<=[.!?])\s+", p.text)]
    return [s for s in found if 60 <= len(s) <= 300]


def drop_letter(s: str, rng: random.Random) -> str:
    """Remove one letter from the middle of a long word."""
    words = s.split()
    long_words = [i for i, w in enumerate(words) if len(w) >= 6 and w.isalpha()]
    if not long_words:
        return ""
    i = rng.choice(long_words)
    words[i] = words[i][:2] + words[i][3:]
    return " ".join(words)


def negate(s: str) -> str:
    """Reverse the meaning: 'we will share' -> 'we will not share'."""
    changed, n = re.subn(r"\b(will|may|shall|can|do)\b(?! not)", r"\1 not", s, count=1)
    return changed if n else ""


def change_number(s: str) -> str:
    """Change the first number: '30 days' -> '37 days'."""
    changed, n = re.subn(r"\b\d+\b", lambda m: str(int(m.group()) + 7), s, count=1)
    return changed if n else ""


def main() -> None:
    """Make the quotes, test them, and count the right decisions."""
    rng = random.Random(2026)                      # fixed seed: the same test every time
    ids = {r["app_id"] for r in read_csv(DATA / "runs" / "scan" / "policies.csv")}
    policies = {}
    for app in read_csv(DATA / "corpus.csv"):
        if app["app_id"] in ids:
            page = (DATA / "snapshots" / f"{app['sha256']}.html").read_text(encoding="utf-8", errors="replace")
            policies[app["app_id"]] = segment(page, "html")

    total, accepted, mistakes = Counter(), Counter(), []
    names = sorted(policies)
    for name in names:
        paragraphs = policies[name]
        whole = " ".join(normalise(p.text) for p in paragraphs)
        own = sentences(paragraphs)
        other = sentences(policies[rng.choice([n for n in names if n != name])])
        cases = []
        for s in rng.sample(own, min(PER_POLICY, len(own))):
            cases += [("copied", s), ("typo", drop_letter(s, rng)), ("negated", negate(s)), ("number", change_number(s))]
        cases += [("borrowed", s) for s in rng.sample(other, min(PER_POLICY, len(other)))]
        for kind, quote in cases:
            # Skip empty cases, and changed or borrowed sentences that really are in this policy.
            if not quote or (kind != "copied" and normalise(quote) in whole):
                continue
            ok = locate_quote(quote, paragraphs).match != "not_found"
            total[kind] += 1
            accepted[kind] += ok
            if ok != SHOULD_ACCEPT[kind]:
                mistakes.append({"app_id": name, "kind": kind, "quote": quote})

    report = {k: {"tested": total[k], "accepted": accepted[k], "should_be_accepted": SHOULD_ACCEPT[k],
                  "correct_percent": round(100 * (accepted[k] if SHOULD_ACCEPT[k] else total[k] - accepted[k]) / total[k], 1)}
              for k in SHOULD_ACCEPT}
    out = DATA / "runs" / "proof_check"
    out.mkdir(parents=True, exist_ok=True)
    (out / "mistakes.json").write_text(json.dumps(mistakes, indent=1, ensure_ascii=False))
    (DATA / "proof_check_summary.json").write_text(json.dumps(report, indent=2))
    print(f"{len(names)} policies")
    for kind, r in report.items():
        print(f"{kind:9} tested {r['tested']:5}  accepted {r['accepted']:5}  correct {r['correct_percent']}%")


if __name__ == "__main__":
    main()
