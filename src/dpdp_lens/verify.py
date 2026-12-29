"""Check the AI's answer with ordinary code. The AI is never trusted alone.

1. Quote check: every quote must really be in the policy, either exactly (ignoring
   spaces, capitals and punctuation) or at least 95% similar for quotes of 25+
   letters. One word alone is never proof. A similar quote must also have the same numbers and negative words, so
   "will not share" can never pass as "will share". If the AI says "present" or
   "partial" without one valid quote, the verdict becomes "unclear".
2. Topic check: the quote must contain a word that belongs to the requirement. For
   "complaint to the Data Protection Board" it must mention the Board. A true
   sentence about something else is not proof, so the verdict becomes "unclear".
3. Scope check: for a data-rights requirement (india_right), if every valid
   quote sits in a paragraph limited to a foreign jurisdiction, the verdict
   becomes "absent" with the flag foreign_scope_only.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

from rapidfuzz import fuzz

from .checklist import Requirement
from .scope import is_foreign_only
from .segment import Paragraph

FUZZY_MIN = 95
FUZZY_MIN_LEN = 25
MIN_WORDS = 2       # one word, such as "data", is in every policy and proves nothing

# Small words that change the meaning. A quote may contain a typing slip, but it may not add, drop or swap these.
MEANING_WORDS = {"not", "no", "never", "cannot", "without", "nor", "neither", "none", "unless", "except", "only", "t"}

# Curly quotes and long dashes are changed to plain ones, so that copies compare equal.
_TRANS = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"',
                        "–": "-", "—": "-", "…": "..."})


def normalise(text: str) -> str:
    """Small letters, no punctuation, single spaces: "Your DATA, safely." -> "your data safely"."""
    text = unicodedata.normalize("NFKC", text).translate(_TRANS).lower()
    text = re.sub(r"[^\w\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


@dataclass
class CheckedEvidence:
    """One quote from the AI, after we looked for it in the policy."""
    paragraph_id: str | None    # where the quote was actually found
    quote: str
    match: str                  # "exact" | "fuzzy" | "not_found"
    score: float
    scope: str | None = None


@dataclass
class Checked:
    """The AI's verdict and our verdict side by side."""
    verdict: str
    model_verdict: str
    evidence: list[CheckedEvidence] = field(default_factory=list)
    flags: list[str] = field(default_factory=list)


def meaning_words(text: str) -> list[str]:
    """The numbers and negative words of a normalised text, e.g. "will not keep for 30 days" -> ["30", "not"].
    ("t" is what is left of "don't" after punctuation is removed.)"""
    return sorted(w for w in text.split() if w in MEANING_WORDS or any(c.isdigit() for c in w))


def same_meaning_words(quote: str, text: str) -> bool:
    """True if the best-matching piece of `text` has the same numbers and negative words as the quote."""
    match = fuzz.partial_ratio_alignment(quote, text)
    # The matched piece can start or end in the middle of a word, so widen it to whole words.
    start = text.rfind(" ", 0, match.dest_start + 1) + 1
    end = text.find(" ", match.dest_end - 1)
    piece = text[start: end if end != -1 else len(text)]
    return meaning_words(quote) == meaning_words(piece)


def locate_quote(quote: str, paragraphs: list[Paragraph], cited_id: str | None = None) -> CheckedEvidence:
    """Look for a quote in the policy: first an exact match, then a nearly exact one."""
    q = normalise(quote)
    if len(q.split()) < MIN_WORDS:
        return CheckedEvidence(None, quote, "not_found", 0.0)
    ordered = sorted(paragraphs, key=lambda p: p.id != cited_id)   # cited paragraph first
    # Try 1: the exact words.
    for p in ordered:
        if q in normalise(p.text):
            return CheckedEvidence(p.id, quote, "exact", 100.0, p.scope)
    # Try 2: nearly the same words (a missing letter), but only for quotes long enough to compare fairly.
    if len(q) >= FUZZY_MIN_LEN:
        best = max(((fuzz.partial_ratio(q, normalise(p.text)), p) for p in ordered),
                   key=lambda x: x[0], default=(0.0, None))
        if best[1] is not None and best[0] >= FUZZY_MIN and same_meaning_words(q, normalise(best[1].text)):
            return CheckedEvidence(best[1].id, quote, "fuzzy", float(best[0]), best[1].scope)
    return CheckedEvidence(None, quote, "not_found", 0.0)


def on_topic(req: Requirement, quote: str) -> bool:
    """Does the quote contain at least one word that belongs to this requirement?"""
    return req.proof_words is None or re.search(req.proof_words, quote, re.IGNORECASE) is not None


def check(req: Requirement, model_out: dict, paragraphs: list[Paragraph],
          quote_check: bool = True, topic_check: bool = True, scope_check: bool = True) -> Checked:
    """Turn the AI's answer into a verdict we can defend."""
    verdict = str(model_out.get("verdict", "unclear")).strip().lower()
    if verdict not in {"present", "partial", "absent", "not_applicable", "unclear"}:
        verdict = "unclear"
    result = Checked(verdict=verdict, model_verdict=verdict)

    # Look for every quote in the real policy.
    for ev in model_out.get("evidence") or []:
        if not isinstance(ev, dict) or not ev.get("quote"):
            continue
        result.evidence.append(locate_quote(str(ev["quote"]), paragraphs, ev.get("paragraph_id")))
    valid = [e for e in result.evidence if e.match != "not_found"]
    if len(valid) < len(result.evidence):
        result.flags.append("some_quotes_not_found")

    if verdict in {"present", "partial"}:
        # Rule 1: no real proof, no credit.
        if quote_check and not valid:
            result.verdict = "unclear"
            result.flags.append("unverified_evidence")
            return result
        # Rule 2: a true sentence about another topic is not proof.
        if topic_check and valid:
            valid = [e for e in valid if on_topic(req, e.quote)]
            if not valid:
                result.verdict = "unclear"
                result.flags.append("off_topic_evidence")
                return result
        # Rule 3: a right given only to, say, EU residents does not help users in India.
        by_id = {p.id: p for p in paragraphs}
        if scope_check and req.india_right and valid and all(
                e.paragraph_id in by_id and is_foreign_only(by_id[e.paragraph_id]) for e in valid):
            result.verdict = "absent"
            result.flags.append("foreign_scope_only")
    return result
