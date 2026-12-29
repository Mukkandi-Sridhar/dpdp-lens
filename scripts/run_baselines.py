"""Run the simpler methods on the 40 test policies, so that DPDP-Lens can be compared with them.

  B0  keyword rules, no AI
  B1  a plain AI: the whole policy and all questions in one prompt, no proof asked (needs an API key)
B2 (our pipeline without the checks) is made by run_audit.py --no-checks.

Only counts are printed. The verdicts for single policies stay in the file, so the person who labels does not see them.

Run: python scripts/run_baselines.py B0
     python scripts/run_baselines.py B1
"""
from __future__ import annotations

import json
import sys
from collections import Counter

from run_audit import DATA, choose      # also loads the .env file

from dpdp_lens.baselines import keyword_baseline, plain_llm_baseline
from dpdp_lens.checklist import load_checklist
from dpdp_lens.llm import LLM
from dpdp_lens.segment import segment


def main() -> None:
    """Run one baseline on the test policies and save its verdicts."""
    name = sys.argv[1] if len(sys.argv) == 2 else ""
    if name not in ("B0", "B1"):
        raise SystemExit("Write B0 or B1 after the command.")
    checklist, llm = load_checklist(), LLM() if name == "B1" else None
    verdicts = {}
    for app in choose("main"):
        page = (DATA / "snapshots" / f"{app['sha256']}.html").read_text(encoding="utf-8", errors="replace")
        paragraphs = segment(page, "html")
        verdicts[app["app_id"]] = (keyword_baseline(paragraphs, checklist) if name == "B0"
                                   else plain_llm_baseline(paragraphs, checklist, llm))
    out = DATA / "runs" / f"{name}.json"
    out.write_text(json.dumps(verdicts, indent=1))
    print(f"{name}: {len(verdicts)} policies, {dict(Counter(v for p in verdicts.values() for v in p.values()))}")


if __name__ == "__main__":
    main()
