"""Ask the AI about one requirement. It must answer with a verdict and exact quotes as proof.

SYSTEM holds the fixed instructions; build_user_message adds the requirement and the paragraphs found by the search.
"""

from __future__ import annotations

from .checklist import Requirement
from .segment import Paragraph

SYSTEM = """You audit privacy notices of apps offered in India against the
Digital Personal Data Protection Act, 2023 (DPDP Act) and DPDP Rules, 2025.

You get ONE requirement and numbered EXCERPTS from one privacy policy. Each
excerpt shows its id, its section heading and a scope label:
  global   no jurisdiction restriction found
  india    explicitly about India
  eu_uk / us_state / other   text limited to residents of a foreign jurisdiction

Rules:
1. Use ONLY the excerpts. Never assume content that is not shown.
2. Verdicts: "present", "partial", "absent", "not_applicable", "unclear".
   Follow the requirement's criteria. If the excerpts do not address the
   requirement, answer "absent". Use "unclear" only when the text is
   genuinely ambiguous.
3. For "present" or "partial" you MUST give evidence: copy the exact words
   from the excerpt, character for character, one or two sentences each
   (at most 300 characters), with the excerpt id. Do not paraphrase, fix
   typos, or join text from different places.
4. Data-rights text inside a section limited to EU/UK/US-state residents does
   not give that right to Indian users. Still quote it, and set applies_to
   to "foreign_only".
5. Be strict: vague promises are at most "partial".

Return one JSON object:
{"verdict": "...",
 "evidence": [{"paragraph_id": "P012", "quote": "exact words"}],
 "applies_to": "all_users" | "india" | "foreign_only" | "unknown",
 "rationale": "one short sentence",
 "confidence": "high" | "medium" | "low"}"""


def build_user_message(req: Requirement, excerpts: list[Paragraph]) -> str:
    """The question for the AI: one requirement, how to decide it, and the paragraphs to read."""
    blocks = []
    for p in excerpts:
        blocks.append(f"[{p.id}] section: {p.section or '(none)'} | scope: {p.scope}\n{p.text}")
    return (
        f"REQUIREMENT {req.id}: {req.title}\n"
        f"QUESTION: {req.question}\n"
        f"CRITERIA:\n{req.criteria()}\n\n"
        f"EXCERPTS:\n\n" + "\n\n".join(blocks)
    )


def judge(llm, req: Requirement, excerpts: list[Paragraph], run: int = 0, temperature: float = 0.0) -> dict:
    """Send the question and return the AI's answer as a dictionary."""
    if not excerpts:
        return {"verdict": "absent", "evidence": [], "applies_to": "unknown",
                "rationale": "No text in the policy matched this requirement.", "confidence": "medium"}
    out = llm.chat_json(SYSTEM, build_user_message(req, excerpts), temperature=temperature, run=run)
    if not isinstance(out.get("evidence"), list):
        out["evidence"] = []
    return out
