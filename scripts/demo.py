"""Demo for the review: shows every step on one real privacy policy.

The policy, the search and the checks are real. The AI answers are SAMPLES written by us, so that the demo needs no
API key and shows the four things that can happen: a true quote, a changed number, an invented sentence, and a true
sentence about the wrong topic.

Run: python scripts/demo.py
"""
from __future__ import annotations

import csv
from pathlib import Path

from dpdp_lens.checklist import load_checklist
from dpdp_lens.retrieve import Retriever
from dpdp_lens.scope import tag_paragraphs
from dpdp_lens.segment import segment
from dpdp_lens.verify import check

DATA = Path(__file__).resolve().parent.parent / "data"
APP = "com.Extramarks.Smartstudy"

# (what this sample shows, requirement id, the quote given as proof). Every sample answer claims "present".
SAMPLES = [
    ("a true quote", "R3",
     "the User's account and all the related personal data will be permanently deleted from our systems within 15 days"),
    ("a quote with a changed number (the policy says 15 days)", "R5",
     "the User's account and all the related personal data will be permanently deleted from our systems within 7 days"),
    ("an invented sentence", "N5",
     "You may file a complaint with the Data Protection Board of India at any time."),
    ("a true sentence about the wrong topic", "D3",
     "We do not sell, trade or share your Information to any third party"),
]


def title(text: str) -> None:
    """Print a heading."""
    print(f"\n{'=' * 90}\n{text}\n{'=' * 90}")


def main() -> None:
    """Show the steps for one app and four sample answers."""
    # Step 1: open the saved policy and cut it into paragraphs.
    with open(DATA / "corpus.csv", encoding="utf-8") as f:
        app = next(row for row in csv.DictReader(f) if row["app_id"] == APP)
    page = (DATA / "snapshots" / f"{app['sha256']}.html").read_text(encoding="utf-8", errors="replace")
    paragraphs = tag_paragraphs(segment(page, "html"))
    title(f"STEP 1: saved policy of {app['name']}")
    print(f"Address     : {app['final_url']}\nFingerprint : {app['sha256'][:16]}...\nParagraphs  : {len(paragraphs)}")

    checklist, retriever = load_checklist(), Retriever(paragraphs)
    for shows, rid, quote in SAMPLES:
        req = checklist.get(rid)
        law = ", ".join(f"{b.instrument} {b.provision}" for b in req.legal_basis)
        title(f"{rid}: {req.title}   [{law}]\nThis sample shows {shows}")

        # Step 2: find the paragraphs that matter for this requirement.
        print("STEP 2: the search finds these paragraphs first")
        for p in retriever.search(req, k=3):
            print(f"   {p.id}: {p.text[:80]}...")

        # Step 3: the AI would answer here. We use a sample answer.
        print(f"\nSTEP 3: SAMPLE AI answer (written by us)\n   verdict : present\n   quote   : \"{quote}\"")
        answer = {"verdict": "present", "evidence": [{"quote": quote}]}

        # Step 4: check the proof with ordinary code.
        result = check(req, answer, paragraphs)
        found = result.evidence[0]
        where = f"yes, in {found.paragraph_id}" if found.match != "not_found" else "NO"
        print(f"\nSTEP 4: our code checks the proof\n   quote found in the policy : {where}")
        print(f"   problem                   : {', '.join(result.flags) or 'none'}")
        print(f"   FINAL VERDICT             : {result.verdict.upper()}")


if __name__ == "__main__":
    main()
