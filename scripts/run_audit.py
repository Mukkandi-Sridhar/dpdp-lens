"""Run the AI audit on a fixed set of saved policies.

  dev    10 policies, one per sector, used to find and fix problems in the method
  main   the 40 policies kept for the final test (never used for fixing the method)
  all    every distinct policy

It reads the saved copies in data/snapshots, not the live websites, so every run sees the same text. Finished policies
are skipped, so a stopped run can be continued. The program stops before the spending limit is passed (see llm.py).

Run: python scripts/run_audit.py --set dev --out data/runs/dev
     python scripts/run_audit.py --set main --no-checks --out data/runs/B2_no_checks     (baseline B2)
     python scripts/run_audit.py --set main --runs 3 --out data/runs/main_3_runs         (are the answers stable?)
"""
from __future__ import annotations

import argparse
import csv
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()      # read the key and settings before llm.py looks at them

from dpdp_lens.audit import AuditConfig, audit_paragraphs  # noqa: E402
from dpdp_lens.llm import LLM, BudgetExceeded  # noqa: E402
from dpdp_lens.report import to_html  # noqa: E402
from dpdp_lens.segment import segment  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / "data"


def read_csv(path: Path) -> list[dict]:
    """Read a CSV file as a list of rows."""
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def choose(which: str) -> list[dict]:
    """Return the apps of one set. The dev set never overlaps with the pilot or main (test) policies."""
    distinct = {r["app_id"] for r in read_csv(DATA / "runs" / "scan" / "policies.csv")}
    apps = {r["app_id"]: r for r in read_csv(DATA / "corpus.csv") if r["app_id"] in distinct}
    if which == "all":
        return list(apps.values())
    sample = read_csv(DATA / "labels" / "sample.csv")
    if which == "main":
        return [apps[r["app_id"]] for r in sample if r["set"] == "main"]
    reserved = {r["app_id"] for r in sample}
    first_free = {}
    for app_id in sorted(apps):
        if app_id not in reserved:
            first_free.setdefault(apps[app_id]["sector"], apps[app_id])   # first free app of each sector
    return list(first_free.values())


def main() -> None:
    """Audit every policy of the chosen set and save the answers."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", choices=["dev", "main", "all"], required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--runs", type=int, default=1, help="ask every question this many times and vote")
    ap.add_argument("--no-checks", action="store_true", help="believe the AI: no quote, topic or scope check")
    args = ap.parse_args()
    checks = not args.no_checks
    config = AuditConfig(runs=args.runs, quote_check=checks, topic_check=checks, scope_check=checks)

    llm = LLM()
    args.out.mkdir(parents=True, exist_ok=True)
    results = args.out / "results.jsonl"          # one line per policy
    done = {json.loads(line)["app_id"] for line in results.read_text().splitlines()} if results.exists() else set()

    def audit(app: dict) -> dict:
        """Audit one saved policy."""
        page = (DATA / "snapshots" / f"{app['sha256']}.html").read_text(encoding="utf-8", errors="replace")
        result = audit_paragraphs(segment(page, "html"), llm, config=config, source=app["url"])
        (args.out / f"{app['app_id']}.html").write_text(to_html(result), encoding="utf-8")
        return {"app_id": app["app_id"], "name": app["name"], "sector": app["sector"], "status": "ok",
                  "snapshot": app["sha256"], "summary": result.summary(), "result": result.to_dict()}

    # Six policies at a time; most of the time is spent waiting for the AI service.
    failed = []
    todo = [app for app in choose(args.set) if app["app_id"] not in done]
    with ThreadPoolExecutor(6) as pool:
        jobs = {pool.submit(audit, app): app for app in todo}
        for job in as_completed(jobs):
            try:
                record = job.result()
            except BudgetExceeded as stop:
                pool.shutdown(cancel_futures=True)
                raise SystemExit(str(stop))
            except Exception as error:             # one failed policy must not lose the others
                failed.append(jobs[job]["app_id"])
                print(f"FAILED {jobs[job]['name']}: {error}", flush=True)
                continue
            with open(results, "a", encoding="utf-8") as f:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
            print(f"{record['name']}: {record['summary']['counts']}   total spent ${llm.spent():.3f}", flush=True)
    if failed:
        raise SystemExit(f"{len(failed)} policies failed: {failed}. Run the same command again to retry them.")


if __name__ == "__main__":
    main()
