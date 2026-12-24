"""Choose the policies to label and write one blind Excel sheet per policy.

Picks 5 pilot policies (one each from 5 sectors) and 40 main policies (4 per sector) with a fixed random seed. A
sheet never shows any tool output. Existing sheets are not overwritten, so labels are safe.

Run: python scripts/make_label_sheets.py
"""
from __future__ import annotations

import csv
import random
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

from dpdp_lens.checklist import load_checklist
from dpdp_lens.segment import segment

DATA = Path(__file__).resolve().parent.parent / "data"
SEED = 2026
PER_SECTOR, PILOT = 4, 5
WRAP = Alignment(wrap_text=True, vertical="top")


def choose(rows: list[dict]) -> list[dict]:
    """Pick the policies at random, but with a fixed seed, so the choice can be repeated and is not ours to bend."""
    rng, sectors = random.Random(SEED), {}
    for r in rows:
        sectors.setdefault(r["sector"], []).append(r)
    main, spare = [], {}
    for s in sorted(sectors):
        order = sorted(sectors[s], key=lambda r: r["app_id"])
        rng.shuffle(order)
        main += [{**r, "set": "main"} for r in order[:PER_SECTOR]]
        spare[s] = order[PER_SECTOR:]
    pilot_sectors = rng.sample([s for s in sorted(spare) if spare[s]], PILOT)
    return [{**spare[s][0], "set": "pilot"} for s in pilot_sectors] + main


def sheet(app: dict, paras, reqs) -> Workbook:
    """Build one Excel file: questions on the first sheet, the policy text on the second."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Labels"
    ws.append(["ID", "Question", "How to decide", "Verdict", "Paragraph no.", "Proof sentence (copy exactly)", "Note"])
    for r in reqs:
        ws.append([r.id, r.question, r.criteria()])
    dv = DataValidation(type="list", formula1='"present,partial,absent,not_applicable,unclear"', allow_blank=True)
    ws.add_data_validation(dv)
    dv.add(f"D2:D{len(reqs) + 1}")
    wp = wb.create_sheet("Policy")
    wp.append(["No.", "Section", "Text"])
    for p in paras:
        # A leading "=" would be read as a formula by Excel.
        wp.append([p.id, " > ".join(p.heading_path), p.text if not p.text.startswith("=") else " " + p.text])
    for w, widths in ((ws, (6, 45, 55, 15, 13, 60, 25)), (wp, (8, 35, 120))):
        for col, width in zip("ABCDEFG", widths):
            w.column_dimensions[col].width = width
        for row in w.iter_rows():
            for c in row:
                c.alignment = WRAP
        for c in w[1]:
            c.font, c.fill = Font(bold=True), PatternFill("solid", fgColor="DDDDDD")
        w.freeze_panes = "A2"
    wb.properties.title = app["name"]
    return wb


def main() -> None:
    """Write the sheets that do not exist yet."""
    distinct = {r["app_id"] for r in csv.DictReader(open(DATA / "runs" / "scan" / "policies.csv"))}
    rows = [r for r in csv.DictReader(open(DATA / "corpus.csv")) if r["app_id"] in distinct]
    reqs = [r for r in load_checklist().requirements if r.method == "llm"]
    chosen = choose(rows)
    written = 0
    for app in chosen:
        path = DATA / "labels" / app["set"] / f"{app['app_id']}.xlsx"
        if path.exists():
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        raw = (DATA / "snapshots" / f"{app['sha256']}.html").read_text(encoding="utf-8", errors="replace")
        sheet(app, segment(raw, "html"), reqs).save(path)
        written += 1
    with open(DATA / "labels" / "sample.csv", "w", newline="") as f:
        w = csv.DictWriter(f, ["set", "app_id", "name", "sector", "sha256", "n_paragraphs"], extrasaction="ignore")
        w.writeheader()
        w.writerows(chosen)
    print(f"{len(chosen)} policies chosen ({PILOT} pilot, {len(chosen) - PILOT} main), {written} sheets written, "
          f"{len(reqs)} questions each")


if __name__ == "__main__":
    main()
