"""The main program: audit one privacy policy against the DPDP checklist.

The steps, in order (see audit_paragraphs):
  1. label every paragraph: does it apply to everyone, or only to foreign residents?   scope.py
  2. find the date of the policy                                                       dates.py
  3. for each requirement, find the 6 most relevant paragraphs                         retrieve.py
  4. ask the AI for a verdict and an exact quote as proof                              judge.py
  5. check the proof with ordinary code, not with AI                                   verify.py
  6. put all the answers together into one report card                                 report.py
"""

from __future__ import annotations

import hashlib
from collections import Counter
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timezone

from . import __version__
from .checklist import Checklist, Requirement, load_checklist
from .dates import ACT_ENACTED, find_page_date, find_policy_date
from .fetch import Snapshot, fetch, fetch_rendered
from .judge import SYSTEM as JUDGE_PROMPT
from .judge import judge
from .retrieve import Retriever
from .scope import tag_paragraphs
from .segment import Paragraph, full_text, segment, text_with_headings
from .verify import check


@dataclass
class AuditConfig:
    """Settings of one audit. Switching a check off lets us measure how much that check helps."""
    runs: int = 1                 # >1 turns on the stability vote (temperature 0.7 for runs after the first)
    k: int = 6                    # excerpts per requirement
    embeddings: bool = True       # hybrid retrieval; False = BM25 only
    quote_check: bool = True      # is the quote really in the policy?
    topic_check: bool = True      # is the quote about the right topic?
    scope_check: bool = True      # does the quoted text cover users in India?
    min_agreement: float = 2 / 3  # share of runs that must agree, else "unclear"


@dataclass
class ItemResult:
    """The answer to one requirement. model_verdicts = what the AI said; verdict = the answer after our checks."""
    id: str
    title: str
    category: str
    kind: str
    verdict: str
    model_verdicts: list[str] = field(default_factory=list)
    checked_verdicts: list[str] = field(default_factory=list)
    agreement: float = 1.0
    evidence: list[dict] = field(default_factory=list)
    flags: list[str] = field(default_factory=list)
    rationale: str = ""
    confidence: str = ""
    applies_to: str = ""
    excerpt_ids: list[str] = field(default_factory=list)
    legal_basis: list[dict] = field(default_factory=list)


@dataclass
class AuditResult:
    """The whole report card, with everything needed to repeat the audit (page fingerprint, versions, settings)."""
    source: str
    rendered: bool
    final_url: str | None
    sha256: str
    fetched_at: str
    audited_at: str
    tool_version: str
    checklist_version: str
    model: str
    prompt_sha: str
    config: dict
    policy_date: str | None
    policy_date_evidence: str
    n_paragraphs: int
    n_chars: int
    scope_counts: dict
    items: list[ItemResult]
    llm_stats: dict

    def to_dict(self) -> dict:
        return asdict(self)

    def summary(self) -> dict:
        """Count the verdicts and give a readiness score: present = 1 point, partial = half a point."""
        statutory = [i for i in self.items if i.kind == "statutory"]
        counts = Counter(i.verdict for i in statutory)
        applicable = [i for i in statutory if i.verdict != "not_applicable"]
        score = (counts["present"] + 0.5 * counts["partial"]) / len(applicable) if applicable else 0.0
        return {"statutory_items": len(statutory), "counts": dict(counts),
                "readiness_score": round(score, 3),
                "foreign_scope_only": [i.id for i in self.items if "foreign_scope_only" in i.flags]}


def _vote(verdicts: list[str], min_agreement: float) -> tuple[str, float]:
    """If the same question was asked several times, keep the majority answer. No clear majority -> "unclear"."""
    top, n = Counter(verdicts).most_common(1)[0]
    agreement = n / len(verdicts)
    return (top if agreement >= min_agreement else "unclear"), agreement


def policy_date(paragraphs: list[Paragraph], snapshot: Snapshot | None = None) -> tuple[date | None, str]:
    """Date from the policy text; if there is none, from the rest of the saved page."""
    d, snippet = find_policy_date(text_with_headings(paragraphs))
    if d is None and snapshot is not None and snapshot.content_type == "html":
        d, snippet = find_page_date(snapshot.read_text())
    return d, snippet


def _rule_T1(req: Requirement, d: date | None, snippet: str) -> ItemResult:
    """Requirement T1, decided by code: is the policy dated on or after the day the Act was passed?"""
    if d is None:
        verdict, why = "unclear", "No last-updated or effective date found."
    elif d >= ACT_ENACTED:
        verdict, why = "present", f"Dated {d.isoformat()}, on or after {ACT_ENACTED.isoformat()}."
    else:
        verdict, why = "absent", f"Dated {d.isoformat()}, before the Act ({ACT_ENACTED.isoformat()})."
    return ItemResult(id=req.id, title=req.title, category=req.category, kind=req.kind, verdict=verdict,
                      rationale=why, evidence=[{"quote": snippet, "match": "rule"}] if snippet else [],
                      confidence="high")


def _rule_S1(req: Requirement, items: list[ItemResult], checklist: Checklist) -> ItemResult:
    """Requirement S1, decided by code: do the rights in the policy cover users in India?"""
    rights = [i for i in items if checklist.get(i.id).india_right]
    foreign = [i.id for i in rights if "foreign_scope_only" in i.flags]
    if foreign:
        verdict, why = "absent", f"Rights found only for foreign residents: {', '.join(foreign)}."
    elif any(i.verdict in {"present", "partial"} for i in rights):
        verdict, why = "present", "Rights that were found are not limited to foreign residents."
    else:
        verdict, why = "unclear", "No data-rights text found, so scope cannot be judged."
    return ItemResult(id=req.id, title=req.title, category=req.category, kind=req.kind, verdict=verdict,
                      rationale=why, flags=[f"foreign:{x}" for x in foreign], confidence="high")


def _judge_requirement(req: Requirement, retriever: Retriever, paragraphs: list[Paragraph], llm,
                       config: AuditConfig) -> ItemResult:
    """Answer one requirement: search, ask the AI, check its proof, vote."""
    # Find the few paragraphs that matter, so the AI does not have to read the whole policy.
    excerpts = retriever.search(req, k=config.k)

    answers, checks = [], []
    for run in range(config.runs):
        # The first run uses temperature 0 (no randomness). Extra runs use 0.7 to see if the answer is stable.
        answer = judge(llm, req, excerpts, run=run, temperature=0.0 if run == 0 else 0.7)
        # Never trust the AI alone: look for its quote in the real policy text.
        checked = check(req, answer, paragraphs, quote_check=config.quote_check,
                        topic_check=config.topic_check, scope_check=config.scope_check)
        answers.append(answer)
        checks.append(checked)

    verdict, agreement = _vote([c.verdict for c in checks], config.min_agreement)
    answer, checked = answers[0], checks[0]      # the first run supplies the quote and the reason shown

    flags = list(checked.flags)
    if config.runs > 1 and agreement < 1.0:
        flags.append("unstable")
    if str(answer.get("applies_to")) == "foreign_only":
        flags.append("model_says_foreign_only")

    return ItemResult(
        id=req.id, title=req.title, category=req.category, kind=req.kind, verdict=verdict,
        model_verdicts=[c.model_verdict for c in checks], checked_verdicts=[c.verdict for c in checks],
        agreement=round(agreement, 3), evidence=[asdict(e) for e in checked.evidence], flags=flags,
        rationale=str(answer.get("rationale", "")), confidence=str(answer.get("confidence", "")),
        applies_to=str(answer.get("applies_to", "")), excerpt_ids=[p.id for p in excerpts],
        legal_basis=[b.model_dump() for b in req.legal_basis],
    )


def audit_paragraphs(paragraphs: list[Paragraph], llm, checklist: Checklist | None = None,
                     config: AuditConfig | None = None, snapshot: Snapshot | None = None,
                     source: str = "") -> AuditResult:
    """Audit a policy that is already cut into paragraphs. This is the heart of the project."""
    checklist = checklist or load_checklist()
    config = config or AuditConfig()

    # Steps 1 and 2: whom does each paragraph cover, and how old is the policy?
    tag_paragraphs(paragraphs)
    found_date, date_evidence = policy_date(paragraphs, snapshot)

    # Steps 3 to 5: the requirements that need reading are answered by the AI and checked by code.
    retriever = Retriever(paragraphs, llm if config.embeddings else None)
    items = [_judge_requirement(req, retriever, paragraphs, llm, config)
             for req in checklist.requirements if req.method == "llm"]

    # Two requirements need no AI. S1 looks at the answers above, so it comes last.
    items.append(_rule_T1(checklist.get("T1"), found_date, date_evidence))
    items.append(_rule_S1(checklist.get("S1"), items, checklist))

    # Step 6: put the answers in checklist order and build the report card.
    order = [r.id for r in checklist.requirements]
    items.sort(key=lambda item: order.index(item.id))
    text = full_text(paragraphs)
    return AuditResult(
        source=source or (snapshot.source if snapshot else ""),
        rendered=bool(snapshot and snapshot.rendered),
        final_url=snapshot.final_url if snapshot else None,
        sha256=snapshot.sha256 if snapshot else hashlib.sha256(text.encode()).hexdigest(),
        fetched_at=snapshot.fetched_at if snapshot else "",
        audited_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        tool_version=__version__, checklist_version=checklist.version,
        model=llm.model, prompt_sha=hashlib.sha256(JUDGE_PROMPT.encode()).hexdigest()[:12],
        config=asdict(config),
        policy_date=found_date.isoformat() if found_date else None,
        policy_date_evidence=date_evidence,
        n_paragraphs=len(paragraphs), n_chars=len(text),
        scope_counts=dict(Counter(p.scope for p in paragraphs)),
        items=items, llm_stats=dict(llm.stats),
    )


# A page with less text than this is probably not the full policy.
MIN_PARAGRAPHS = 8
MIN_CHARS = 3000


def load_policy(source: str, snapshot_dir: str = "data/snapshots", render: str = "auto") -> tuple[Snapshot, list[Paragraph]]:
    """Download a policy and cut it into paragraphs.

    render: "auto" (use headless Chrome only if the plain page has too little text), "always" or "never"."""
    is_url = source.startswith(("http://", "https://"))
    if render == "always" and is_url:
        snap = fetch_rendered(source, snapshot_dir)
        return snap, segment(snap.read_text(), "html")
    snap = fetch(source, snapshot_dir=snapshot_dir)
    paragraphs = segment(snap.read_text(), snap.content_type)
    too_little = len(paragraphs) < MIN_PARAGRAPHS or len(full_text(paragraphs)) < MIN_CHARS
    if render == "auto" and is_url and too_little:
        rsnap = fetch_rendered(source, snapshot_dir)
        rparas = segment(rsnap.read_text(), "html")
        if len(full_text(rparas)) > len(full_text(paragraphs)):
            return rsnap, rparas
    return snap, paragraphs


def audit_source(source: str, llm, checklist: Checklist | None = None, config: AuditConfig | None = None,
                 snapshot_dir: str = "data/snapshots", render: str = "auto") -> AuditResult:
    """Audit a policy given by its web address (or a local file)."""
    snap, paragraphs = load_policy(source, snapshot_dir, render)
    if len(paragraphs) < 3:
        raise ValueError(f"Only {len(paragraphs)} paragraphs extracted from {source}; "
                         "the page may need JavaScript or may not be a privacy policy.")
    return audit_paragraphs(paragraphs, llm, checklist, config, snapshot=snap, source=source)
