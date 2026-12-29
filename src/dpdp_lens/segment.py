"""Turn a policy (HTML or plain text) into paragraphs that remember their section.

Each paragraph keeps its heading path, e.g. ["Privacy Policy", "Your Rights",
"EEA Residents"], because the section a sentence sits in decides whom it
applies to (see scope.py).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from bs4 import BeautifulSoup, NavigableString, Tag

HEADINGS = {"h1": 1, "h2": 2, "h3": 3, "h4": 4, "h5": 5, "h6": 6}
BLOCKS = {"p", "li", "td", "th", "dd", "dt", "blockquote", "pre", "div", "section", "article"}
LEAF_BLOCKS = {"p", "li", "td", "th", "dd", "dt", "blockquote", "pre"}
# Parts of a web page that are not policy text.
DROP = ["script", "style", "noscript", "svg", "nav", "footer", "header", "form", "button",
        "iframe", "select", "option", "template"]

MERGE_UNDER = 700     # merge small neighbours under the same heading up to this many chars
SPLIT_OVER = 1500     # split paragraphs longer than this at the ends of sentences


@dataclass
class Paragraph:
    """One piece of the policy: a number (P001, P002, ...), its text and the headings above it."""
    id: str
    text: str
    heading_path: list[str] = field(default_factory=list)
    scope: str = "global"          # set by scope.tag_paragraphs
    scope_reason: str = ""

    @property
    def section(self) -> str:
        """The headings joined, e.g. "Privacy Policy > Your Rights"."""
        return " > ".join(self.heading_path)


def _clean(text: str) -> str:
    """Join lines and remove extra or invisible spaces."""
    text = text.replace(" ", " ").replace("​", "")
    return re.sub(r"\s+", " ", text).strip()


def _looks_like_heading(tag: Tag, text: str) -> bool:
    """<p><strong>Your Rights</strong></p> style headings."""
    if len(text) > 90 or text.endswith((".", ",", ";")):
        return False
    strong = tag.find(["strong", "b"])
    if strong is None:
        return False
    return _clean(strong.get_text(" ")) == text


LINK_DENSITY_MAX = 0.6   # skip a block if more than 60% of it is links


def _link_density(tag: Tag, text: str) -> float:
    """How much of the text is links (0 to 1). Menus are almost all links."""
    if len(text) < 40:
        return 0.0
    linked = sum(len(_clean(a.get_text(" "))) for a in tag.find_all("a"))
    return linked / len(text)


def _has_block_child(tag: Tag) -> bool:
    """True if the tag contains other blocks, so its text will be read from those instead."""
    return any(isinstance(c, Tag) and (c.name in BLOCKS or c.name in HEADINGS)
               for c in tag.descendants)


def _raw_blocks_html(html: str) -> list[tuple[list[str], str]]:
    """Read a web page from top to bottom and return (headings above, text) for every block of text."""
    soup = BeautifulSoup(html, "html.parser")
    for name in DROP:
        for t in soup.find_all(name):
            t.decompose()
    root = soup.find("main") or soup.find("article") or soup.body or soup
    # Some sites wrap the whole page in <article>; prefer the largest of main/article/body.
    candidates = [t for t in (soup.find("main"), soup.find("article"), soup.body) if t is not None]
    if candidates:
        root = max(candidates, key=lambda t: len(t.get_text(" ")))

    # `stack` holds the headings above the current position, e.g. [(1, "Policy"), (2, "Your Rights")].
    stack: list[tuple[int, str]] = []
    out: list[tuple[list[str], str]] = []
    for tag in root.find_all(True):
        if tag.name in HEADINGS:
            text = _clean(tag.get_text(" "))
            if not text:
                continue
            level = HEADINGS[tag.name]
            # A new heading closes all headings of the same or a lower level.
            stack = [(lv, t) for lv, t in stack if lv < level] + [(level, text)]
            continue
        if tag.find_parent(list(HEADINGS)) is not None:
            continue
        is_leaf = tag.name in LEAF_BLOCKS and not _has_block_child(tag)
        is_text_div = tag.name in {"div", "section", "article"} and not _has_block_child(tag)
        if not (is_leaf or is_text_div):
            continue
        text = _clean(tag.get_text(" "))
        if not text:
            continue
        if _link_density(tag, text) > LINK_DENSITY_MAX:
            continue   # menus and link lists that are not inside <nav>
        if _looks_like_heading(tag, text):
            level = (stack[-1][0] + 1) if stack else 6
            level = min(level, 7)
            stack = [(lv, t) for lv, t in stack if lv < level] + [(level, text)]
            continue
        out.append(([t for _, t in stack], text))
    return out


SENTENCE_END = (".", ",", ";", ":", "!", "?", "\u0964")      # the last one is the Hindi full stop


def _text_blocks(text: str) -> list[str]:
    """Cut a plain text into blocks. Normally an empty line separates them. Text copied from a web page or a PDF often
    has only single line breaks; then a new block starts after a finished sentence or around a short title line."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    blocks = [b for b in re.split(r"\n\s*\n", text) if b.strip()]
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    if len(blocks) > len(lines) / 12:
        return blocks
    longest = max((len(line) for line in lines), default=0)
    out: list[str] = []
    previous = ""
    for line in lines:
        finished = previous.endswith((".", ":", ";", "!", "?", "\u0964"))
        # A line much shorter than the others, without a full stop, is a title and not the middle of a sentence.
        after_title = bool(previous) and not finished and len(previous) < min(60, longest * 0.6)
        if not out or finished or (after_title and not line[0].islower()):
            out.append(line)
        else:
            out[-1] += " " + line
        previous = line
    return out


def _raw_blocks_text(text: str) -> list[tuple[list[str], str]]:
    """The same for a plain text. A short line without a full stop is the heading of the text below it."""
    out: list[tuple[list[str], str]] = []
    heading: list[str] = []
    waiting = ""            # a possible heading that has no text below it yet
    for block in map(_clean, _text_blocks(text)):
        if not block:
            continue
        if len(block) < 80 and not block.endswith(SENTENCE_END):
            if waiting:
                out.append((list(heading), waiting))      # two short lines in a row: keep the first one as text
            waiting = block
            continue
        if waiting:
            heading, waiting = [waiting], ""
        out.append((list(heading), block))
    if waiting:
        out.append((list(heading), waiting))
    return out


def _split_long(text: str) -> list[str]:
    """Cut a very long paragraph into smaller ones at the ends of sentences."""
    if len(text) <= SPLIT_OVER:
        return [text]
    sentences = re.split(r"(?<=[.!?])\s+", text)
    chunks, cur = [], ""
    for s in sentences:
        if cur and len(cur) + len(s) + 1 > SPLIT_OVER:
            chunks.append(cur)
            cur = s
        else:
            cur = f"{cur} {s}".strip()
    if cur:
        chunks.append(cur)
    return chunks


def segment(content: str, content_type: str = "html") -> list[Paragraph]:
    """Turn a whole policy into numbered paragraphs."""
    raw = _raw_blocks_html(content) if content_type == "html" else _raw_blocks_text(content)

    # drop exact duplicates (menus repeated, nested wrappers)
    seen, unique = set(), []
    for path, text in raw:
        if text in seen:
            continue
        seen.add(text)
        unique.append((path, text))

    # join small neighbours under the same heading, so that a paragraph is not just three words
    merged: list[tuple[list[str], str]] = []
    for path, text in unique:
        if merged and merged[-1][0] == path and len(merged[-1][1]) + len(text) < MERGE_UNDER:
            merged[-1] = (path, f"{merged[-1][1]} {text}")
        else:
            merged.append((path, text))

    # cut what is too long and give every paragraph its number
    paragraphs: list[Paragraph] = []
    for path, text in merged:
        for chunk in _split_long(text):
            paragraphs.append(Paragraph(id=f"P{len(paragraphs) + 1:03d}", text=chunk, heading_path=path))
    return paragraphs


def full_text(paragraphs: list[Paragraph]) -> str:
    """The whole policy as one text."""
    return "\n".join(p.text for p in paragraphs)


def text_with_headings(paragraphs: list[Paragraph]) -> str:
    """Paragraph text with each new heading inserted once, in document order
    (some policies put 'Updated 15 May 2026' in a heading)."""
    out, seen = [], set()
    for p in paragraphs:
        for h in p.heading_path:
            if h not in seen:
                seen.add(h)
                out.append(h)
        out.append(p.text)
    return "\n".join(out)
