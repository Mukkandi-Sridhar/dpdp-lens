"""The quick check: no AI, no key, no cost.

It looks for the search phrases of each requirement and shows the sentence where one was found. This is the same rule as
baseline B0. It shows where to look; it does not give a verdict, because a phrase can appear in a sentence that means
something else.
"""
from __future__ import annotations

import html
import re
from dataclasses import dataclass

from .audit import policy_date
from .checklist import Checklist, load_checklist
from .dates import ACT_ENACTED
from .fetch import Snapshot
from .scope import is_foreign_only, tag_paragraphs
from .segment import Paragraph


@dataclass
class QuickItem:
    """What was found for one requirement."""
    id: str
    title: str
    found: bool
    sentence: str = ""
    paragraph_id: str = ""
    foreign_only: bool = False      # found, but only in text for people in other countries


def _sentence(text: str, phrase: str) -> str:
    """The sentence of `text` that contains the phrase."""
    for sentence in re.split(r"(?<=[.!?])\s+", text):
        if phrase in sentence.lower():
            return sentence
    return text[:300]


def quick_check(paragraphs: list[Paragraph], checklist: Checklist | None = None,
                snapshot: Snapshot | None = None) -> list[QuickItem]:
    """Look for the phrases of every requirement. Text for users in India is preferred to text for other countries."""
    checklist = checklist or load_checklist()
    tag_paragraphs(paragraphs)
    items = []
    for req in checklist.requirements:
        if req.method != "llm":
            continue
        hits = [(p, q.lower()) for p in paragraphs for q in req.queries if q.lower() in p.text.lower()]
        hits.sort(key=lambda hit: is_foreign_only(hit[0]))
        if not hits:
            items.append(QuickItem(req.id, req.title, False))
            continue
        paragraph, phrase = hits[0]
        items.append(QuickItem(req.id, req.title, True, _sentence(paragraph.text, phrase), paragraph.id,
                               req.india_right and is_foreign_only(paragraph)))
    found, _ = policy_date(paragraphs, snapshot)
    after = found is not None and found >= ACT_ENACTED
    items.append(QuickItem("T1", checklist.get("T1").title, after, f"Dated {found.isoformat()}" if found else "No date found"))
    order = [r.id for r in checklist.requirements]
    return sorted(items, key=lambda item: order.index(item.id))


def status(item: QuickItem) -> str:
    """The result in words."""
    if item.id == "T1":
        return "yes" if item.found else "no or not known"
    if item.foreign_only:
        return "only for other countries"
    return "words found" if item.found else "words not found"


NOTE = ("Quick check without AI. “Words found” is not a verdict: read the sentence to see what it means. "
        "“Words not found” can also mean that the policy uses other words. Not legal advice.")


def to_table(items: list[QuickItem]) -> str:
    """The result as an HTML table."""
    rows = "".join(f"<tr><td>{i.id}</td><td>{html.escape(i.title)}</td><td>{status(i)}</td><td>{html.escape(i.sentence[:400])}"
                   f"{f' <span class=muted>({i.paragraph_id})</span>' if i.paragraph_id else ''}</td></tr>" for i in items)
    return f"<table><tr><th>No.</th><th>Requirement</th><th>Result</th><th>Sentence in the policy</th></tr>{rows}</table>"
