"""Read the checklist: the 23 requirements taken from the DPDP Act and Rules.

The requirements live in checklists/dpdp.yaml, not in the code, so a lawyer can read and correct them.
Pydantic checks the file while loading; a spelling mistake in a field stops the program at once.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field, model_validator

VERDICTS = ("present", "partial", "absent", "not_applicable", "unclear")
Verdict = Literal["present", "partial", "absent", "not_applicable", "unclear"]

DEFAULT_CHECKLIST = Path(__file__).resolve().parent / "checklists" / "dpdp.yaml"


class LegalBasis(BaseModel):
    """Where a requirement comes from, e.g. Act, s.5(1)(i)."""
    instrument: Literal["act", "rules"]
    provision: str
    verified: bool = False


class Requirement(BaseModel):
    """One thing to check, with the rules for deciding the verdict."""
    id: str
    category: str
    kind: Literal["statutory", "derived"]
    title: str
    question: str
    present_if: str | None = None
    partial_if: str | None = None
    absent_if: str | None = None
    unclear_if: str | None = None
    not_applicable_if: str | None = None
    legal_basis: list[LegalBasis] = Field(default_factory=list)
    queries: list[str] = Field(default_factory=list)
    proof_words: str | None = None      # pattern: a quote without any of these words is off the topic
    india_right: bool = False
    method: Literal["llm", "rule"] = "llm"

    def criteria(self) -> str:
        """The deciding rules as a list, to show to the AI."""
        parts = []
        for name in ("present_if", "partial_if", "absent_if", "unclear_if", "not_applicable_if"):
            value = getattr(self, name)
            if value:
                parts.append(f"- {name.replace('_if', '').upper()} if: {value}")
        return "\n".join(parts)


class Checklist(BaseModel):
    """All requirements together."""
    version: str
    instrument_names: dict[str, str]
    requirements: list[Requirement]

    @model_validator(mode="after")
    def _unique_ids(self) -> "Checklist":
        """Stop if two requirements have the same id."""
        ids = [r.id for r in self.requirements]
        dupes = {i for i in ids if ids.count(i) > 1}
        if dupes:
            raise ValueError(f"duplicate requirement ids: {sorted(dupes)}")
        return self

    def get(self, req_id: str) -> Requirement:
        """Find one requirement by its id, e.g. "N1"."""
        for r in self.requirements:
            if r.id == req_id:
                return r
        raise KeyError(req_id)

    def unverified(self) -> list[tuple[str, LegalBasis]]:
        """Legal references not yet compared with the official Gazette text."""
        return [(r.id, b) for r in self.requirements for b in r.legal_basis if not b.verified]


def load_checklist(path: str | Path | None = None) -> Checklist:
    """Read the checklist file."""
    with open(path or DEFAULT_CHECKLIST, encoding="utf-8") as f:
        return Checklist.model_validate(yaml.safe_load(f))
