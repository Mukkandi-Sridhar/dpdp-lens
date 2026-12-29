"""Command line: dpdp-lens audit | quick | batch | web | checklist."""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()      # read the key, spending limit and speed before llm.py looks at them

from .audit import AuditConfig, audit_paragraphs  # noqa: E402
from .checklist import load_checklist  # noqa: E402
from .intake import explain, open_policy  # noqa: E402
from .llm import BudgetExceeded  # noqa: E402
from .quick import NOTE, quick_check, status  # noqa: E402
from .report import to_html, to_markdown  # noqa: E402


def _slug(text: str) -> str:
    """Turn a web address into a safe file name."""
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60] or "policy"


def _llm(args):
    """Prepare the connection to the AI model."""
    from .llm import LLM
    return LLM(cache_path=args.cache, model=args.model)


def _config(args) -> AuditConfig:
    """Read the audit settings from the command line."""
    return AuditConfig(runs=args.runs, k=args.k, embeddings=not args.no_embeddings,
                       quote_check=not args.no_quote_check, topic_check=not args.no_topic_check,
                       scope_check=not args.no_scope_check)


def cmd_audit(args) -> int:
    """Audit one policy and save the report card."""
    checklist = load_checklist(args.checklist)
    snapshot, paragraphs = open_policy(args.source, args.snapshots, args.render)
    result = audit_paragraphs(paragraphs, _llm(args), checklist, _config(args), snapshot=snapshot, source=args.source)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    name = args.name or _slug(args.source.split("//")[-1])
    (out / f"{name}.json").write_text(json.dumps(result.to_dict(), indent=2, ensure_ascii=False))
    (out / f"{name}.md").write_text(to_markdown(result))
    (out / f"{name}.html").write_text(to_html(result))
    print(to_markdown(result))
    print(f"\nSaved {out / name}.json/.md/.html · LLM: {result.llm_stats}", file=sys.stderr)
    return 0


def cmd_quick(args) -> int:
    """Look for the words of each requirement, without AI."""
    snapshot, paragraphs = open_policy(args.source, args.snapshots, args.render)
    for item in quick_check(paragraphs, load_checklist(args.checklist), snapshot):
        print(f"{item.id:3} {item.title:50} {status(item):25} {item.sentence[:110]}")
    print(f"\n{NOTE}")
    return 0


def cmd_batch(args) -> int:
    """CSV columns: app_id,name,sector,url. Writes one JSON line per app; skips apps already done."""
    checklist = load_checklist(args.checklist)
    llm = _llm(args)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    results_path = out / "results.jsonl"
    done = set()
    if results_path.exists():
        done = {json.loads(line)["app_id"] for line in results_path.read_text().splitlines() if line.strip()}
    with open(args.csv, newline="", encoding="utf-8-sig") as f:      # -sig: Excel adds an invisible mark at the start
        apps = list(csv.DictReader(f))
    if not apps or not {"app_id", "url"} <= apps[0].keys():
        raise ValueError(f"{args.csv} needs at least one row and the columns app_id and url.")
    for row in apps:
        if row["app_id"] in done:
            continue
        record = {"app_id": row["app_id"], "name": row.get("name"), "sector": row.get("sector"), "url": row["url"]}
        try:
            snapshot, paragraphs = open_policy(row["url"], args.snapshots, args.render)
            result = audit_paragraphs(paragraphs, llm, checklist, _config(args), snapshot=snapshot, source=row["url"])
            record.update(status="ok", summary=result.summary(), result=result.to_dict())
            (out / f"{_slug(row['app_id'])}.html").write_text(to_html(result))
        except BudgetExceeded:
            raise           # stop the whole run, do not record it as a failed policy
        except Exception as exc:  # keep going; failures are part of the dataset
            record.update(status="error", error=f"{type(exc).__name__}: {exc}")
        with open(results_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
        print(f"{row['app_id']}: {record['status']}", file=sys.stderr)
    return 0


def cmd_web(args) -> int:
    """Open the demo web page on this computer."""
    from .web import serve
    serve(args.port)
    return 0


def cmd_checklist(args) -> int:
    """Print the requirements and their legal sections."""
    checklist = load_checklist(args.checklist)
    if args.unverified:
        for req_id, basis in checklist.unverified():
            print(f"{req_id}\t{basis.instrument}\t{basis.provision}")
        return 0
    for r in checklist.requirements:
        refs = ", ".join(f"{b.instrument} {b.provision}" for b in r.legal_basis) or "(derived)"
        print(f"{r.id:3} [{r.category}] {r.title}  — {refs}")
    return 0


def main(argv: list[str] | None = None) -> int:
    """Read the command and run it."""
    p = argparse.ArgumentParser(prog="dpdp-lens", description="DPDP-Lens: Evidence-Verified LLM Auditing of Privacy Policies under India's DPDP Act, 2023.")
    p.add_argument("--checklist", default=None, help="checklist YAML (default: the one in the package)")
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(sp):
        sp.add_argument("--out", default="data/reports")
        sp.add_argument("--snapshots", default="data/snapshots")
        sp.add_argument("--cache", default="data/cache.sqlite")
        sp.add_argument("--model", default=None)
        sp.add_argument("--runs", type=int, default=1, help="repeat each judgement and vote (stability)")
        sp.add_argument("--k", type=int, default=6, help="excerpts per requirement")
        sp.add_argument("--no-embeddings", action="store_true", help="BM25 only")
        sp.add_argument("--no-quote-check", action="store_true", help="ablation")
        sp.add_argument("--no-topic-check", action="store_true", help="ablation")
        sp.add_argument("--no-scope-check", action="store_true", help="ablation")
        sp.add_argument("--render", choices=["auto", "always", "never"], default="auto",
                        help="run the page's JavaScript in headless Chrome (auto: only when little text is found)")

    a = sub.add_parser("audit", help="audit one policy URL or local file")
    a.add_argument("source")
    a.add_argument("--name", default=None)
    common(a)
    a.set_defaults(fn=cmd_audit)

    q = sub.add_parser("quick", help="look for the words of each requirement, without AI or a key")
    q.add_argument("source")
    q.add_argument("--snapshots", default="data/snapshots")
    q.add_argument("--render", choices=["auto", "always", "never"], default="auto")
    q.set_defaults(fn=cmd_quick)

    b = sub.add_parser("batch", help="audit every app in a CSV")
    b.add_argument("csv")
    common(b)
    b.set_defaults(fn=cmd_batch)

    w = sub.add_parser("web", help="open the demo web page on this computer")
    w.add_argument("--port", type=int, default=8010)
    w.set_defaults(fn=cmd_web)

    c = sub.add_parser("checklist", help="print the checklist")
    c.add_argument("--unverified", action="store_true", help="list legal references not yet checked")
    c.set_defaults(fn=cmd_checklist)

    args = p.parse_args(argv)
    if getattr(args, "model", "x") is None:
        from .llm import DEFAULT_MODEL
        args.model = DEFAULT_MODEL
    try:
        return args.fn(args)
    except KeyboardInterrupt:
        print("Stopped.", file=sys.stderr)
        return 130
    except Exception as error:
        print(f"Error: {explain(error)}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
