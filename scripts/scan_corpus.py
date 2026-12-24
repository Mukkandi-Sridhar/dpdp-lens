"""Rule-based scan of the collected policies (no AI). Measures what the text MENTIONS, not whether it complies.

Each distinct policy page is counted once, even if several apps share it. Every hit is saved with its snippet in
data/runs/scan/hits.csv so that it can be read and checked by hand. Totals go to data/scan_summary.json.

Run: python scripts/scan_corpus.py
"""
from __future__ import annotations

import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from dpdp_lens.audit import ACT_ENACTED
from dpdp_lens.dates import find_page_date, find_policy_date
from dpdp_lens.scope import FOREIGN, tag_paragraphs
from dpdp_lens.segment import segment, text_with_headings

DATA = Path(__file__).resolve().parent.parent / "data"
I = re.I
# What to look for. Each pattern was corrected after reading its matches by hand.
MENTIONS = {
    "dpdp_act": re.compile(r"Digital Personal Data Protection|\bDPDPA?\b"),
    "it_act_spdi": re.compile(r"Information Technology Act|Sensitive Personal Data or Information|\bSPDI\b", I),
    "board": re.compile(r"(?<!European )(?<!EU )Data Protection Board", I),
    "grievance_officer": re.compile(r"grievance(?:\s+redress\w*)?(?:\s+and\s+\w+)?\s+officer|nodal (?:grievance )?officer", I),
    "withdraw_consent": re.compile(r"(?:withdraw\w*|revok\w+)\s+(?:of\s+)?(?:(?:your|his|her|their|the|any|such|my|this|that)\s+)*(?:\w+\s+)?consent|consent\s+(?:\w+\s+){0,6}(?:withdrawn|revoked)", I),
    "nominate": re.compile(r"(?:right to|can|may|to)\s+nominate\b|nominat\w+[^.]{0,120}(?:death|incapacity|exercise)", I),
    "erase": re.compile(r"(?:right to|request|ask)[^.]{0,80}(?:delet|eras)\w*|(?:delet|eras)\w*\s+(?:of\s+)?(?:your|the|his|her)\s+(?:\w+\s+)?(?:account|data|information|personal)", I),
    "indian_language": re.compile(r"Eighth Schedule|\b(?:Hindi|Tamil|Telugu|Bengali|Marathi|Kannada|Malayalam|Gujarati)\b|vernacular|(?:regional|Indian) languages?", I),
    "breach_notice": re.compile(r"(?:will|shall|may(?: attempt to)?|to)\s+(?:also\s+)?(?:promptly\s+)?(?:notify|inform|intimate)\s+(?:you|the|affected|any affected|users|proper)[^.]{0,120}\bbreach|"
                                r"\bbreach[^.]{0,200}(?:will|shall|may(?: attempt to)?|to|be)\s+(?:also\s+)?(?:promptly\s+)?(?:notify|inform|intimate|notified|informed)\b", I),
}
RIGHTS = re.compile(r"right to (?:access|erasure|delet\w+|rectif\w+|correct\w*|data portability|object|restrict)|"
                    r"right of (?:access|erasure|rectification)|(?:delet|eras)\w*\s+(?:of\s+)?your\s+(?:personal\s+)?(?:data|information|account)|"
                    r"withdraw\w*\s+(?:your\s+)?consent", I)
# Narrower: named legal rights only ("right to access", "right to erasure"...), not "you can delete your account".
FORMAL = re.compile(r"right to (?:access|erasure|delet\w+|rectif\w+|correct\w*|data portability|object|restrict)|"
                    r"right of (?:access|erasure|rectification)", I)
AGE = re.compile(r"(?:under|below|less than|at least|over|above|attained|minimum age of|not completed)\s+(?:the\s+)?(?:age\s+)?(?:of\s+)?(13|14|16|18|thirteen|fourteen|sixteen|eighteen)\b|"
                 r"\b(13|14|16|18|thirteen|sixteen|eighteen)\s*(?:\(\w+\)\s*)?years", I)
WORDS = {"thirteen": "13", "fourteen": "14", "sixteen": "16", "eighteen": "18"}


def snippet(text: str, m: re.Match) -> str:
    """The match with some text around it, so that a person can judge it."""
    return re.sub(r"\s+", " ", text[max(0, m.start() - 90): m.end() + 130]).strip()


def scan(app: dict) -> tuple[dict, list]:
    """Check one policy for every pattern. Returns its row of yes/no answers and the matches found."""
    raw = next((DATA / "snapshots").glob(f"{app['sha256']}.[ht]*")).read_text(encoding="utf-8", errors="replace")
    paras = tag_paragraphs(segment(raw, "html"))
    text = text_with_headings(paras)
    row, hits = {"app_id": app["app_id"], "name": app["name"], "sector": app["sector"]}, []
    d, ev = find_policy_date(text)
    if d is None:
        d, ev = find_page_date(raw)
    row["date"] = d.isoformat() if d else ""
    row["date_class"] = "none" if d is None else ("after_act" if d >= ACT_ENACTED else "before_act")
    if d:
        hits.append((app["app_id"], "date", row["date"], ev))
    for key, rx in MENTIONS.items():
        m = rx.search(text)
        row[key] = bool(m)
        if m:
            hits.append((app["app_id"], key, "", snippet(text, m)))
    foreign = [p for p in paras if p.scope in FOREIGN]
    rights = [p for p in paras if RIGHTS.search(" ".join(p.heading_path[-1:]) + " " + p.text)]
    row["has_foreign_section"] = bool(foreign)
    row["has_rights_text"] = bool(rights)
    row["rights_foreign_only"] = bool(rights) and all(p.scope in FOREIGN for p in rights)
    formal = [p for p in paras if FORMAL.search(" ".join(p.heading_path[-1:]) + " " + p.text)]
    row["formal_rights"] = bool(formal)
    row["formal_rights_foreign_only"] = bool(formal) and all(p.scope in FOREIGN for p in formal)
    if row["formal_rights_foreign_only"]:
        hits += [(app["app_id"], "formal_rights_foreign_only", p.scope, f"[{p.scope_reason}] {p.text[:250]}") for p in formal]
    if row["rights_foreign_only"]:
        hits += [(app["app_id"], "rights_foreign_only", p.scope, f"[{p.scope_reason}] {p.text[:250]}") for p in rights]
    ages = set()
    for p in paras:
        if re.search(r"child|minor|parent|guardian", p.text, I):
            for m in AGE.finditer(p.text):
                a = (m.group(1) or m.group(2)).lower()
                ages.add(WORDS.get(a, a))
                hits.append((app["app_id"], "age", WORDS.get(a, a), snippet(p.text, m)))
    row["ages"] = "/".join(sorted(ages))
    row["child_age_below_18"] = bool(ages & {"13", "14", "16"})
    row["child_age_18"] = "18" in ages and not row["child_age_below_18"]
    return row, hits


def rejected() -> set[tuple[str, str]]:
    """Matches that were read and found to be false, listed with the reason in data/scan_review.csv."""
    path = DATA / "scan_review.csv"
    return {(r["app_id"], r["check"]) for r in csv.DictReader(open(path))} if path.exists() else set()


def main() -> None:
    """Scan every distinct policy, remove the false matches found by reading, and save the totals."""
    bad = rejected()
    apps = [r for r in csv.DictReader(open(DATA / "corpus.csv")) if r["status"] == "ok"]
    seen, distinct = set(), []
    for a in apps:
        key = a["final_url"].split("#")[0]
        if key not in seen and a["sha256"] not in seen:
            distinct.append(a)
        seen |= {key, a["sha256"]}
    rows, hits = [], []
    for a in distinct:
        r, h = scan(a)
        for k in r:
            if (a["app_id"], k) in bad:
                r[k] = "" if k == "date" else False
                if k == "date":
                    r["date_class"] = "none"
        rows.append(r)
        hits += h
    out = DATA / "runs" / "scan"
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "policies.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    with open(out / "hits.csv", "w", newline="") as f:
        csv.writer(f).writerows([("app_id", "check", "value", "snippet"), *hits])
    n = len(rows)
    checks = [*MENTIONS, "has_foreign_section", "has_rights_text", "rights_foreign_only", "formal_rights", "formal_rights_foreign_only", "child_age_below_18", "child_age_18"]
    by_sector = defaultdict(lambda: Counter())
    for r in rows:
        by_sector[r["sector"]]["n"] += 1
        for c in checks:
            by_sector[r["sector"]][c] += r[c]
        by_sector[r["sector"]][r["date_class"]] += 1
    summary = {"apps_listed": sum(1 for _ in csv.DictReader(open(DATA / "corpus.csv"))), "apps_collected": len(apps),
               "distinct_policies": n, "date_class": dict(Counter(r["date_class"] for r in rows)),
               "mentions": {c: sum(r[c] for r in rows) for c in checks},
               "by_sector": {k: dict(v) for k, v in by_sector.items()}}
    (DATA / "scan_summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps({k: v for k, v in summary.items() if k != "by_sector"}, indent=2))


if __name__ == "__main__":
    main()
