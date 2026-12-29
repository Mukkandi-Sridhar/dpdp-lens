import hashlib
import re
from pathlib import Path

import pytest

from dpdp_lens.checklist import load_checklist
from dpdp_lens.scope import tag_paragraphs
from dpdp_lens.segment import segment

EXAMPLE = Path(__file__).parent.parent / "src" / "dpdp_lens" / "examples" / "example_policy.html"


class FakeLLM:
    """Stands in for llm.LLM. `answers` maps requirement id -> model output
    (or a list of outputs, one per run). Embeddings are deterministic hashes."""

    model = "fake-model"

    def __init__(self, answers=None):
        self.answers = answers or {}
        self.stats = {"calls": 0, "cache_hits": 0, "prompt_tokens": 0, "completion_tokens": 0}
        self.prompts = []

    def chat_json(self, system, user, temperature=0.0, run=0, max_tokens=700):
        self.stats["calls"] += 1
        self.prompts.append(user)
        m = re.match(r"REQUIREMENT (\w+):", user)
        ans = self.answers.get(m.group(1) if m else None,
                               {"verdict": "absent", "evidence": [], "rationale": "not found"})
        if isinstance(ans, list):
            ans = ans[min(run, len(ans) - 1)]
        return ans

    def embed(self, texts):
        out = []
        for t in texts:
            h = hashlib.sha256(t.encode()).digest()
            out.append([b / 255 for b in h[:16]])
        return out


@pytest.fixture
def checklist():
    return load_checklist()


@pytest.fixture
def policy_html():
    return EXAMPLE.read_text(encoding="utf-8")


@pytest.fixture
def paragraphs(policy_html):
    return tag_paragraphs(segment(policy_html, "html"))


@pytest.fixture
def fake_llm():
    return FakeLLM
