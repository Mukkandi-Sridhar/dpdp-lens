"""Measure how good a system is, by comparing its verdicts with the verdicts of a human.

Both inputs map policy id -> {requirement id -> verdict}. Only items labelled by the human AND answered by the
system are compared; missing answers are counted and reported, never dropped silently.
"""

from __future__ import annotations

import math
import random
from collections import Counter

Labels = dict[str, dict[str, str]]
MET = {"present", "partial"}     # verdicts that say "the policy covers this"


def pairs(human: Labels, system: Labels) -> list[tuple[str, str, str, str]]:
    """List (policy, requirement, human verdict, system verdict) for every item that both answered."""
    return [(pid, rid, h, system[pid][rid]) for pid, items in human.items() for rid, h in items.items()
            if pid in system and rid in system[pid]]


def accuracy(ps) -> float:
    """Share of verdicts that are the same as the human's."""
    return sum(h == s for *_, h, s in ps) / len(ps) if ps else math.nan


def false_compliance_rate(ps) -> float:
    """Of the items the human marked absent, the share the system called present or partial."""
    absent = [s for *_, h, s in ps if h == "absent"]
    return sum(s in MET for s in absent) / len(absent) if absent else math.nan


def cohen_kappa(ps) -> float:
    """Agreement beyond luck: 0 = no better than guessing, 1 = perfect."""
    n = len(ps)
    if not n:
        return math.nan
    ch, cs = Counter(h for *_, h, _ in ps), Counter(s for *_, s in ps)
    expected = sum(ch[k] * cs[k] for k in ch) / n ** 2
    return 1.0 if expected == 1 else (accuracy(ps) - expected) / (1 - expected)


def macro_f1(ps) -> float:
    """F1 score of each verdict type, then the plain average, so that rare verdicts count as much as common ones."""
    classes = {h for *_, h, _ in ps}
    scores = []
    for c in classes:
        tp = sum(h == c and s == c for *_, h, s in ps)
        wrong = sum((h == c) != (s == c) for *_, h, s in ps)
        scores.append(2 * tp / (2 * tp + wrong))
    return sum(scores) / len(scores) if scores else math.nan


METRICS = {"accuracy": accuracy, "false_compliance_rate": false_compliance_rate, "cohen_kappa": cohen_kappa,
           "macro_f1": macro_f1}


def bootstrap_ci(ps, metric, n: int = 2000, seed: int = 0) -> tuple[float, float]:
    """95% interval, resampling whole policies (items of one policy are not independent)."""
    groups: dict[str, list] = {}
    for p in ps:
        groups.setdefault(p[0], []).append(p)
    ids, rng = sorted(groups), random.Random(seed)
    values = []
    for _ in range(n):
        v = metric([p for i in rng.choices(ids, k=len(ids)) for p in groups[i]])
        if not math.isnan(v):
            values.append(v)
    values.sort()
    return (values[int(0.025 * len(values))], values[int(0.975 * len(values)) - 1]) if values else (math.nan, math.nan)


def mcnemar(human: Labels, a: Labels, b: Labels) -> dict:
    """Is system A really better than B, or was it luck? Uses only the items where exactly one of them is right
    (exact two-sided McNemar test). A p-value below 0.05 means the difference is unlikely to be luck."""
    ra = {(p, r): h == s for p, r, h, s in pairs(human, a)}
    rb = {(p, r): h == s for p, r, h, s in pairs(human, b)}
    common = ra.keys() & rb.keys()
    only_a = sum(ra[k] and not rb[k] for k in common)
    only_b = sum(rb[k] and not ra[k] for k in common)
    n = only_a + only_b
    p = min(1.0, 2 * sum(math.comb(n, i) for i in range(min(only_a, only_b) + 1)) / 2 ** n) if n else 1.0
    return {"only_a_right": only_a, "only_b_right": only_b, "p_value": p}


def evaluate(human: Labels, system: Labels) -> dict:
    """All measures for one system, each with its 95% range."""
    ps = pairs(human, system)
    out = {"items": len(ps), "unanswered": sum(len(v) for v in human.values()) - len(ps)}
    for name, fn in METRICS.items():
        lo, hi = bootstrap_ci(ps, fn)
        out[name] = {"value": round(fn(ps), 4), "ci95": [round(lo, 4), round(hi, 4)]}
    return out
