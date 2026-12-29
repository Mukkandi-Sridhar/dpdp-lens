"""Show an audit result as a report card, either as Markdown text or as one HTML page."""

from __future__ import annotations

import html

from .audit import AuditResult

ICON = {"present": "✅", "partial": "🟡", "absent": "❌", "not_applicable": "➖", "unclear": "❔"}
# The reasons behind a verdict, in plain words.
FLAGS = {"unverified_evidence": "proof not found in the policy", "off_topic_evidence": "proof is about another topic",
         "some_quotes_not_found": "one quote not found", "foreign_scope_only": "only for people in other countries",
         "model_says_foreign_only": "AI: only for people in other countries", "unstable": "answers changed when asked again"}
DISCLAIMER = ("Automated readiness check of the policy TEXT only, not legal advice and not an "
              "assessment of the company's actual practices. Most DPDP Rules notice duties apply "
              "from about 13 May 2027. Section references were checked against the Gazette text by a "
              "student, not a lawyer.")


def _evidence(item) -> list[str]:
    """Only the quotes that were really found in the policy."""
    return [e["quote"] for e in item.evidence if e.get("match") in ("exact", "fuzzy", "rule")]


def to_markdown(r: AuditResult) -> str:
    """Report card as Markdown (used in the terminal)."""
    s = r.summary()
    lines = [
        "# DPDP-Lens report card", "",
        f"**Policy:** {r.final_url or r.source}  ",
        f"**Policy date:** {r.policy_date or 'not found'}  ",
        f"**Audited:** {r.audited_at} · model `{r.model}` · checklist v{r.checklist_version} · "
        f"snapshot `{r.sha256[:12]}`", "",
        f"**Readiness score:** {s['readiness_score']:.0%} of {s['statutory_items']} statutory items "
        f"(present = 1, partial = ½)", "",
        "| | ID | Requirement | Verdict | Proof (quoted from the policy) |",
        "|---|---|---|---|---|",
    ]
    for i in r.items:
        proof = " / ".join(f"“{q[:180]}”" for q in _evidence(i)[:2]) or i.rationale
        flags = f" `{', '.join(i.flags)}`" if i.flags else ""
        lines.append(f"| {ICON.get(i.verdict, '')} | {i.id} | {i.title} | {i.verdict}{flags} | "
                     f"{proof.replace('|', '/')} |")
    lines += ["", f"_{DISCLAIMER}_", ""]
    return "\n".join(lines)


def to_html(r: AuditResult) -> str:
    """Report card as a web page. html.escape stops text from a policy from being run as code."""
    s = r.summary()
    rows = []
    for i in r.items:
        quotes = "".join(f"<blockquote>{html.escape(q)}</blockquote>" for q in _evidence(i)[:3])
        flags = "".join(f'<span class="flag">{html.escape(FLAGS.get(f, f))}</span>' for f in i.flags)
        rows.append(
            f'<tr class="v-{i.verdict}"><td class="icon">{ICON.get(i.verdict, "")}</td>'
            f"<td><b>{i.id}</b></td><td>{html.escape(i.title)}<div class='why'>{html.escape(i.rationale)}</div></td>"
            f"<td>{i.verdict.replace('_', ' ')}{flags}</td><td>{quotes}</td></tr>")
    counts = " · ".join(f"{ICON[k]} {k.replace('_', ' ')}: {v}" for k, v in sorted(s["counts"].items()))
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>DPDP-Lens report card · Evidence-Verified LLM Auditing under India's DPDP Act, 2023</title>
<style>
body{{font:15px/1.5 system-ui,-apple-system,Segoe UI,sans-serif;color:#1d1d1f;max-width:1100px;margin:2rem auto;padding:0 1rem}}
h1{{font-size:1.5rem;margin:0 0 .25rem}} .meta{{color:#555;font-size:.9rem}}
.score{{font-size:2.4rem;font-weight:700;margin:1rem 0 0}}
table{{border-collapse:collapse;width:100%;margin-top:1rem}} td{{border-top:1px solid #e5e5e5;padding:.6rem .5rem;vertical-align:top}}
td.icon{{font-size:1.2rem;width:2rem}} .why{{color:#666;font-size:.85rem}}
blockquote{{margin:.2rem 0;padding:.3rem .6rem;background:#f6f6f2;border-left:3px solid #999;font-size:.85rem}}
.flag{{display:inline-block;margin-left:.4rem;padding:0 .4rem;border-radius:4px;background:#fde8e8;color:#8a1c1c;font-size:.75rem}}
.note{{color:#666;font-size:.8rem;margin-top:1.5rem}} td,blockquote{{overflow-wrap:anywhere}}
@media(max-width:700px){{table,tbody,tr,td{{display:block}} td{{border:0;padding:.15rem 0}} tr{{border-top:1px solid #ccc;padding:.6rem 0}} td.icon{{float:left}}}}
</style></head><body>
<h1>DPDP-Lens report card</h1>
<div class="meta">{html.escape(r.final_url or r.source)}<br>
Policy date: {r.policy_date or "not found"} · audited {r.audited_at} · model {html.escape(r.model)} ·
checklist v{r.checklist_version} · snapshot {r.sha256[:12]}</div>
<div class="score">{s["readiness_score"]:.0%}</div>
<div class="meta">readiness on {s["statutory_items"]} statutory items (present = 1, partial = ½) · {counts}</div>
<table>{"".join(rows)}</table>
<p class="note">{html.escape(DISCLAIMER)}</p>
</body></html>"""
