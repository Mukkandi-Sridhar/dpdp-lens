"""Find a policy's last-updated / effective date (used by requirement T1)."""

from __future__ import annotations

import re
from datetime import date

ACT_ENACTED = date(2023, 8, 11)   # the day the DPDP Act was published in the Gazette

_MONTHS = {m: i for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july", "august",
     "september", "october", "november", "december"], start=1)}
_MONTHS.update({m[:3]: i for m, i in list(_MONTHS.items())})
_MONTHS["sept"] = 9

_MON = r"(?P<mon>Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|Sept?(?:ember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\.?"
_PATTERNS = [
    re.compile(r"(?P<d>\d{1,2})\s*(?:st|nd|rd|th)?[\s-]+(?:of\s+)?" + _MON + r",?[\s-]+(?P<y>\d{4})", re.I),   # 12th March, 2024; 24-August-2026
    re.compile(_MON + r"\s+(?P<d>\d{1,2})(?:st|nd|rd|th)?,?\s+(?P<y>\d{4})", re.I),                    # March 12, 2024
    re.compile(r"(?P<y>\d{4})-(?P<m>\d{2})-(?P<d>\d{2})"),                                             # 2024-03-12
    re.compile(r"(?P<d>\d{1,2})[./-](?P<m>\d{1,2})[./-](?P<y>\d{4})"),                                 # 12/03/2024 (Indian DD/MM)
    re.compile(_MON + r",?\s+(?P<y>\d{4})", re.I),                                                     # March 2024
]
# Words that announce the date of a policy. Other dates in the text (laws, examples) are ignored.
_CUE = re.compile(r"(last\s+(?:updated|modified|revised|amended)|effective(?:\s+(?:date|from|as of))?|"
                  r"\b(?:updated|modified)(?:\s+(?:on|as of))?|revised\s+on|date of last revision|version date)", re.I)


def _parse(m: re.Match) -> date | None:
    """Turn a matched date into a real date; None if it is impossible (e.g. 45 March)."""
    g = m.groupdict()
    try:
        y = int(g["y"])
        mon = _MONTHS[g["mon"].lower().rstrip(".")] if g.get("mon") else int(g["m"])
        d = int(g["d"]) if g.get("d") else 1
        result = date(y, mon, d)
    except (KeyError, ValueError, TypeError):
        return None
    return result if 1995 <= result.year <= 2100 else None


def _first_date(text: str) -> date | None:
    """The earliest date written in a short piece of text."""
    best = None
    for pattern in _PATTERNS:
        m = pattern.search(text)
        if m and (best is None or m.start() < best[0]):
            parsed = _parse(m)
            if parsed:
                best = (m.start(), parsed)
    return best[1] if best else None


def find_policy_date(text: str) -> tuple[date | None, str]:
    """Return (date, evidence snippet). Looks for a cue such as 'Last updated'
    and reads the first date within 60 characters after it. If several cues
    exist, the most recent date wins."""
    found: list[tuple[date, str]] = []
    for cue in _CUE.finditer(text):
        window = text[cue.start(): cue.end() + 60]
        d = _first_date(window[cue.end() - cue.start():])
        if d:
            found.append((d, window.strip()))
    if not found:
        return None, ""
    return max(found, key=lambda x: x[0])


def find_page_date(html: str) -> tuple[date | None, str]:
    """Like find_policy_date, but over the whole page. Fallback for dates that sit in a short line or banner
    outside the policy body. Site-wide footers are skipped: many government sites print today's date there."""
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript", "nav"]):
        tag.decompose()
    for tag in soup("footer"):
        if not tag.find_parent("main"):
            tag.decompose()
    return find_policy_date(re.sub(r"\s+", " ", soup.get_text(" ")))
