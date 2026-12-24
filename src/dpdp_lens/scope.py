"""Tag each paragraph with the jurisdiction it applies to.

Many Indian apps copy GDPR or CCPA text: "If you are a resident of the EEA,
you have the right to erasure". That right does not cover Indian users, so a
DPDP rights requirement cannot be satisfied by it. This module decides, per
paragraph, whether its text is limited to a foreign jurisdiction.

Labels:
  global    no restriction found (applies to everyone, including India)
  india     explicitly about India / Indian law
  eu_uk     limited to the EU, EEA, UK or Switzerland (GDPR)
  us_state  limited to California or another US state / US residents
  other     limited to another named foreign jurisdiction
A paragraph is "foreign-only" when its label is eu_uk, us_state or other.
"""

from __future__ import annotations

import re

from .segment import Paragraph

FOREIGN = {"eu_uk", "us_state", "other"}

_MARKERS = {
    "eu_uk": r"GDPR|General Data Protection Regulation|EEA|European Economic Area|European Union|\bEU\b|"
             r"\bUK\b|United Kingdom|Switzerland|Swiss",
    "us_state": r"California|CCPA|CPRA|Virginia|Colorado|Connecticut|Utah|Nevada|Texas|Oregon|"
                r"United States|\bU\.S\.|\bUS residents",
    "other": r"Brazil|LGPD|Singapore|PDPA|Canada|PIPEDA|Australia|Japan|South Korea|China|PIPL|"
             r"Philippines|Indonesia|Vietnam|Turkey|KVKK|South Africa|POPIA",
    "india": r"\bIndia\b|\bIndian\b|DPDP|Digital Personal Data Protection|Information Technology Act|SPDI",
}
# Case-sensitive on purpose: "eu", "uk", "us" are common lower-case substrings.
_MARKER_RE = {k: re.compile(v) for k, v in _MARKERS.items()}

# Only naming a country is not enough ("our servers are in the United States"). There must be a
# restriction phrase directly followed by a foreign marker, e.g. "If you are a
# resident of the EEA", "for users located in California", "EEA residents".
_RESTRICT = re.compile(
    r"(?i:if you (?:are|reside|live)(?: a resident)?(?: of| in)?|residents? of|"
    r"users? (?:in|from|located in|based in)|individuals? (?:in|located in|based in)|"
    r"(?:applies|apply) (?:only )?to (?:users|individuals|residents|persons) (?:in|of)|"
    r"for (?:users|individuals|residents|consumers) (?:in|of|located in))\s+(?i:the\s+)?"
    r"(?P<place>[A-Z][\w.]*(?:\s+[A-Z][\w.]*){0,3})"
    r"|(?P<place2>EEA|EU|UK|California|European Economic Area|European Union)\s+(?:residents|users|consumers|data subjects)"
    r"|(?i:if you are an?)\s+(?P<place3>[A-Z][\w.]*(?:\s+[A-Z][\w.]*){0,2})\s+(?i:resident|consumer|user)",
)


def _label_for(text: str) -> str | None:
    """Which foreign region does this text name? None if it names none."""
    for label in ("eu_uk", "us_state", "other"):
        if _MARKER_RE[label].search(text):
            return label
    return None


def classify_heading(heading: str) -> str | None:
    """Region named in a heading. A heading about India always wins."""
    if _MARKER_RE["india"].search(heading):
        return "india"
    return _label_for(heading)


def classify_text(text: str) -> tuple[str | None, str]:
    """Return (label, reason) if the paragraph's own text restricts it."""
    for m in _RESTRICT.finditer(text):
        place = m.group("place") or m.group("place2") or m.group("place3") or ""
        if _MARKER_RE["india"].search(place):
            return "india", m.group(0)
        label = _label_for(place)
        if label:
            return label, m.group(0)
    return None, ""


def tag_paragraphs(paragraphs: list[Paragraph]) -> list[Paragraph]:
    """Write the scope label on every paragraph, and remember why."""
    for p in paragraphs:
        # The nearest heading with a jurisdiction marker wins.
        label, reason = None, ""
        for heading in reversed(p.heading_path):
            label = classify_heading(heading)
            if label:
                reason = f"heading: {heading}"
                break
        # The paragraph's own words are used when the heading does not already limit it.
        text_label, text_reason = classify_text(p.text)
        if text_label and (label is None or label == "india"):
            label, reason = text_label, f"text: {text_reason}"
        p.scope = label or "global"
        p.scope_reason = reason
    return paragraphs


def is_foreign_only(p: Paragraph) -> bool:
    """True if the paragraph applies only to people outside India."""
    return p.scope in FOREIGN
