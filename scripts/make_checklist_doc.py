"""Regenerate docs/CHECKLIST.md from the checklist YAML.

    .venv/bin/python scripts/make_checklist_doc.py
"""

from pathlib import Path

from dpdp_lens.checklist import load_checklist

GROUPS = {
    "notice": "Notice: what the policy must tell users",
    "rights": "Rights: what users can ask for",
    "grievance": "Grievance: whom to contact and complain to",
    "data_handling": "Data handling: keeping, protecting and sharing data",
    "children": "Children (under 18)",
    "scope": "Scope: do the rights cover Indian users?",
    "currency": "Currency: is the policy up to date?",
}

OUT = Path(__file__).resolve().parents[1] / "docs" / "CHECKLIST.md"


def main() -> None:
    """Write the checklist as a readable Markdown page."""
    cl = load_checklist()
    n_unverified = len(cl.unverified())
    lines = [
        "# The DPDP-Lens checklist (v" + cl.version + ")", "",
        "> **Project:** DPDP-Lens: Evidence-Verified LLM Auditing of Privacy Policies under India's DPDP Act, 2023", "",
        "> Generated from `src/dpdp_lens/checklists/dpdp.yaml` by "
        "`scripts/make_checklist_doc.py`. Do not edit by hand; edit the YAML and regenerate.", "",
        f"**{len(cl.requirements)} requirements.** "
        f"{sum(r.kind == 'statutory' for r in cl.requirements)} come from the law (statutory) and "
        f"{sum(r.kind == 'derived' for r in cl.requirements)} are measurements this project adds (derived).", "",
        (f"⚠️ **{n_unverified} legal references are not yet verified** against the official Gazette text. "
         if n_unverified else "All legal references were checked against the official Gazette text by a student, not a lawyer. ")
        + "See [law/review.md](law/review.md).", "",
        "## How to read this", "",
        "| Column | Meaning |", "|---|---|",
        "| **ID** | Short code used in reports (N = notice, R = rights, G = grievance, D = data handling, "
        "C = children, S = scope, T = time/currency) |",
        "| **Checked by** | `AI + proof` = the model decides and must quote the policy; `rule` = computed by code |",
        "| **India-only right** | ✔ = a right found only in an EU/UK/US-state section does **not** count |",
        "| **Law** | Section of the Act (`Act s.`) or rule of the Rules (`Rules r.`); ⏳ = not yet verified |", "",
    ]
    for group, heading in GROUPS.items():
        reqs = [r for r in cl.requirements if r.category == group]
        if not reqs:
            continue
        lines += [f"## {heading}", ""]
        for r in reqs:
            law = "; ".join(
                f"{'Act' if b.instrument == 'act' else 'Rules'} {b.provision}{'' if b.verified else ' ⏳'}"
                for b in r.legal_basis) or "derived (not a legal duty by itself)"
            lines += [
                f"### {r.id}. {r.title}", "",
                f"**Question asked:** {r.question}", "",
                "| | |", "|---|---|",
                f"| **Type** | {r.kind} |",
                f"| **Checked by** | {'rule' if r.method == 'rule' else 'AI + proof'} |",
                f"| **India-only right** | {'✔' if r.india_right else '—'} |",
                f"| **Law** | {law} |",
            ]
            for name, label in (("present_if", "✅ Present if"), ("partial_if", "🟡 Partial if"),
                                ("absent_if", "❌ Absent if"), ("unclear_if", "❔ Unclear if"),
                                ("not_applicable_if", "➖ Not applicable")):
                value = getattr(r, name)
                if value:
                    lines.append(f"| **{label}** | {value} |")
            if r.queries:
                lines.append(f"| **Search words** | {', '.join(r.queries)} |")
            lines.append("")
    lines += [
        "## Summary table", "",
        "| ID | Requirement | Type | Checked by | India-only right |", "|---|---|---|---|---|",
    ]
    for r in cl.requirements:
        lines.append(f"| {r.id} | {r.title} | {r.kind} | {'rule' if r.method == 'rule' else 'AI + proof'} | "
                     f"{'✔' if r.india_right else ''} |")
    lines.append("")
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
