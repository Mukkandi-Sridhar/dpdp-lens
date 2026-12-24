"""The spending limit, tested with a pretend OpenAI client (no network, no cost)."""
from types import SimpleNamespace as NS

import pytest

from dpdp_lens.llm import LLM, BudgetExceeded


def fake_client(calls):
    """A client that answers every question and says it used 1 million input tokens ($0.15 with gpt-4o-mini)."""
    def create(**kwargs):
        calls.append(kwargs["model"])
        return NS(choices=[NS(message=NS(content='{"verdict": "absent"}'))],
                  usage=NS(prompt_tokens=1_000_000, completion_tokens=0))
    return NS(chat=NS(completions=NS(create=create)))


def test_program_stops_at_the_limit_and_remembers_it(tmp_path):
    calls = []
    def new():
        return LLM(cache_path=tmp_path / "c.sqlite", model="gpt-4o-mini", client=fake_client(calls), budget=0.20)
    llm = new()
    llm.chat_json("s", "question 1")
    assert llm.spent() == pytest.approx(0.15)
    llm.chat_json("s", "question 1")                 # same question: saved answer, no cost
    assert len(calls) == 1
    llm.chat_json("s", "question 2")                 # spending is now 0.30, above the limit
    with pytest.raises(BudgetExceeded):
        new().chat_json("s", "question 3")           # a new run still remembers the spending
    assert len(calls) == 2


def test_model_without_a_known_price_is_refused(tmp_path):
    llm = LLM(cache_path=tmp_path / "c.sqlite", model="unknown-model", client=fake_client([]))
    with pytest.raises(ValueError):
        llm.chat_json("s", "question")


def test_openrouter_uses_the_company_name_in_front(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    assert LLM._service_name("gpt-4o-mini") == "gpt-4o-mini"
    monkeypatch.setenv("OPENROUTER_API_KEY", "test")
    assert LLM._service_name("gpt-4o-mini") == "openai/gpt-4o-mini"


def test_many_policies_can_be_audited_at_the_same_time(tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    client = NS(chat=NS(completions=NS(create=lambda **k: NS(
        choices=[NS(message=NS(content='{"verdict": "absent"}'))], usage=NS(prompt_tokens=10, completion_tokens=1)))))
    llm = LLM(cache_path=tmp_path / "c.sqlite", model="gpt-4o-mini", client=client, tpm_limit=10**9)
    with ThreadPoolExecutor(8) as pool:
        answers = list(pool.map(lambda n: llm.chat_json("s", f"question {n}"), range(400)))
    assert len(answers) == 400 and llm.stats["cache_hits"] == 0
