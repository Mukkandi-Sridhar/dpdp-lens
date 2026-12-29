"""The last step: compare DPDP-Lens and the simpler methods with the human labels, in one command.

It refuses to run until all 40 test sheets are complete, so that nobody reports a number from half of the data.

Run: python scripts/final_results.py
"""
from __future__ import annotations

import json

from check_labels import check_sheet
from evaluate import DATA, read_labels, read_run

from dpdp_lens.evaluate import evaluate, mcnemar

RUNS = DATA / "runs"
SYSTEMS = {"DPDP-Lens": RUNS / "all" / "results.jsonl", "B0 keyword rules": RUNS / "B0.json",
           "B1 plain AI": RUNS / "B1.json", "B2 without our checks": RUNS / "B2_no_checks" / "results.jsonl"}


def main() -> None:
    """Measure every system that has been run, and save a table."""
    folder = DATA / "labels" / "main"
    sheets = sorted(p for p in folder.glob("*.xlsx") if not p.name.startswith("~$"))
    not_ready = [p.stem for p in sheets if check_sheet(p)[2]]
    if not_ready or not sheets:
        raise SystemExit(f"{len(not_ready)} of {len(sheets)} test sheets are not complete. "
                         "Run: python scripts/check_labels.py data/labels/main")
    human = read_labels(folder)
    runs = {name: read_run(path) if path.suffix == ".jsonl" else json.loads(path.read_text())
            for name, path in SYSTEMS.items() if path.exists()}
    report = {"policies_labelled": len(human), "not_run": [n for n in SYSTEMS if n not in runs],
              "systems": {name: evaluate(human, run) for name, run in runs.items()},
              "mcnemar_vs_DPDP-Lens": {n: mcnemar(human, runs["DPDP-Lens"], r) for n, r in runs.items() if n != "DPDP-Lens"}}
    (DATA / "final_results.json").write_text(json.dumps(report, indent=2))

    print("| System | Accuracy | False compliance rate | Cohen's kappa | Macro F1 |\n|---|---|---|---|---|")
    for name, m in report["systems"].items():
        cells = [f"{m[k]['value']:.3f} ({m[k]['ci95'][0]:.3f} to {m[k]['ci95'][1]:.3f})"
                 for k in ("accuracy", "false_compliance_rate", "cohen_kappa", "macro_f1")]
        print(f"| {name} | " + " | ".join(cells) + " |")
    if report["not_run"]:
        print("Not run yet:", ", ".join(report["not_run"]))


if __name__ == "__main__":
    main()
