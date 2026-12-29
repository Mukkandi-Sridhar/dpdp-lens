"""Open a policy safely: everything that can go wrong before the audit starts is checked here.

The web page and the command line both use open_policy, so both give the same clear messages.
"""
from __future__ import annotations

import re
import subprocess

import httpx

from .audit import load_policy
from .fetch import Snapshot
from .llm import BudgetExceeded
from .segment import Paragraph, full_text, segment

MIN_TEXT = 500              # letters; less than this is not a full policy
MIN_ENGLISH = 0.7           # share of the letters that must be English letters
POLICY_WORDS = re.compile(r"privacy|personal (?:data|information)|your (?:data|information)|we collect", re.I)


def check_text(paragraphs: list[Paragraph]) -> list[Paragraph]:
    """Refuse a text that the tool cannot judge fairly, and say why."""
    text = full_text(paragraphs)
    if len(text) < MIN_TEXT:
        raise ValueError(f"Too little text was found ({len(text)} letters). Copy the full policy and paste it as text.")
    letters = [c for c in text if c.isalpha()]
    if sum(c.isascii() for c in letters) < MIN_ENGLISH * len(letters):
        raise ValueError("This policy is not in English. DPDP-Lens can check only English policies for now.")
    if not POLICY_WORDS.search(text):
        raise ValueError("This does not look like a privacy policy. Check the link.")
    return paragraphs


def open_text(text: str) -> list[Paragraph]:
    """Paragraphs of a pasted policy."""
    return check_text(segment(text, "text"))


def open_policy(source: str, snapshot_dir: str = "data/snapshots", render: str = "auto") -> tuple[Snapshot, list[Paragraph]]:
    """Open a web address or a file and return the saved copy and its paragraphs."""
    try:
        snapshot, paragraphs = load_policy(source, snapshot_dir, render)
    except (RuntimeError, subprocess.TimeoutExpired):
        if render != "auto":
            raise
        # Chrome is missing or too slow. Use the plain page; check_text decides whether it has enough text.
        snapshot, paragraphs = load_policy(source, snapshot_dir, "never")
    return snapshot, check_text(paragraphs)


def explain(error: Exception) -> str:
    """Turn an error into a sentence that a person can act on."""
    paste = " Open the policy in your browser, copy the text and paste it instead."
    if isinstance(error, httpx.HTTPStatusError):
        code = error.response.status_code
        return ("The page was not found (404). Check the link." if code == 404 else
                f"The website refused to open the page (error {code})." + paste)
    if isinstance(error, httpx.TimeoutException):
        return "The website took too long to answer." + paste
    if isinstance(error, (httpx.HTTPError, httpx.InvalidURL)):
        return "The website could not be reached. Check the link and your internet connection."
    if isinstance(error, FileNotFoundError):
        return f"The file was not found: {error.filename}"
    if isinstance(error, (BudgetExceeded, ValueError)):
        return str(error)
    name = type(error).__name__
    known = {"AuthenticationError": "The API key was refused. It may have expired. Put a new key in the .env file and start again.",
             "OpenAIError": "There is no API key. Add one to the .env file, or use the quick check, which needs no key.",
             "RateLimitError": "The AI service is busy or your credit is used up. Try again later.",
             "APIConnectionError": "The AI service could not be reached. Check your internet connection.",
             "APITimeoutError": "The AI service took too long to answer. Try again."}
    return known.get(name, f"The policy could not be checked ({name}: {str(error)[:150]}).")
