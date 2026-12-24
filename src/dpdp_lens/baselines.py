"""Baselines: simpler methods that DPDP-Lens is compared with. If we cannot beat them, our checks are not worth it.

B0 keyword   a requirement is "present" if any of its query phrases appears.
B1 plain LLM the whole policy in one prompt, all requirements at once, no
             evidence required and no checks. This is how most people would
             "just ask ChatGPT".
B2 LLM+quotes is the full pipeline with quote_check, topic_check and
             scope_check all False (see AuditConfig); no separate code needed.
"""

from __future__ import annotations

from .checklist import Checklist
from .segment import Paragraph, full_text

MAX_POLICY_CHARS = 60_000


def keyword_baseline(paragraphs: list[Paragraph], checklist: Checklist) -> dict[str, str]:
    """B0: say "present" if any search phrase of the requirement appears anywhere. No AI."""
    text = full_text(paragraphs).lower()
    return {r.id: ("present" if any(q.lower() in text for q in r.queries) else "absent")
            for r in checklist.requirements if r.method == "llm"}


B1_SYSTEM = """You check an Indian app's privacy policy against the Digital
Personal Data Protection Act, 2023. For every requirement listed, answer with
one of: "present", "partial", "absent", "not_applicable", "unclear".
Return a JSON object mapping requirement id to verdict, e.g. {"N1": "present"}."""


def plain_llm_baseline(paragraphs: list[Paragraph], checklist: Checklist, llm) -> dict[str, str]:
    """B1: give the AI the whole policy and all questions at once, and believe the answers."""
    reqs = [r for r in checklist.requirements if r.method == "llm"]
    listing = "\n".join(f"{r.id}: {r.question}" for r in reqs)
    policy = full_text(paragraphs)[:MAX_POLICY_CHARS]
    out = llm.chat_json(B1_SYSTEM, f"REQUIREMENTS:\n{listing}\n\nPRIVACY POLICY:\n{policy}", max_tokens=400)
    return {r.id: str(out.get(r.id, "unclear")).lower() for r in reqs}
