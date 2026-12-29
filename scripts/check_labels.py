"""Check the filled label sheets for blanks and copying mistakes. It never changes a sheet and never shows AI answers.

Run: python scripts/check_labels.py data/labels/pilot
"""
from __future__ import annotations

import sys
from pathlib import Path

from openpyxl import load_workbook

from dpdp_lens.segment import Paragraph
from dpdp_lens.verify import locate_quote

VERDICTS = {"present", "partial", "absent", "not_applicable", "unclear"}


def check_sheet(path: Path) -> tuple[int, int, list[str]]:
    """Return (answers filled, questions, problems) for one sheet."""
    book = load_workbook(path, data_only=True)
    paragraphs = [Paragraph(id=str(r[0]), text=str(r[2] or ""), heading_path=[])
                  for r in book["Policy"].iter_rows(min_row=2, values_only=True) if r[0]]
    rows = [r for r in book["Labels"].iter_rows(min_row=2, values_only=True) if r[0]]
    filled, problems = 0, []
    for row in rows:
        rid, verdict, number, proof = row[0], str(row[3] or "").strip(), str(row[4] or "").strip(), str(row[5] or "").strip()
        if not verdict:
            problems.append(f"{rid}: no answer yet")
            continue
        filled += 1
        if verdict not in VERDICTS:
            problems.append(f"{rid}: '{verdict}' is not one of the allowed answers")
        if verdict in ("present", "partial"):
            if not proof:
                problems.append(f"{rid}: '{verdict}' needs a proof sentence")
                continue
            found = locate_quote(proof, paragraphs, number)
            if found.match == "not_found":
                problems.append(f"{rid}: the proof sentence is not in the policy, copy it again")
            elif number and found.paragraph_id != number:
                problems.append(f"{rid}: the proof is in {found.paragraph_id}, but the sheet says {number}")
    return filled, len(rows), problems


def main() -> None:
    """Check every sheet of a folder. Ends with an error code if anything must be corrected."""
    folder = Path(sys.argv[1]) if len(sys.argv) == 2 else Path("data/labels/pilot")
    sheets = sorted(p for p in folder.glob("*.xlsx") if not p.name.startswith("~$"))
    ready = 0
    for path in sheets:
        filled, total, problems = check_sheet(path)
        if not filled:
            print(f"{path.stem}: blank")
            continue
        print(f"{path.stem}: {filled} of {total} answered, " + (f"{len(problems)} to correct" if problems else "OK"))
        for problem in problems:
            print(f"    {problem}")
        ready += not problems
    print(f"\n{ready} of {len(sheets)} sheets are ready.")
    if not sheets or ready < len(sheets):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
