"""Talk to the AI model: OpenAI GPT-4o-mini by default (needs an OpenRouter or OpenAI key in the .env file).

Every call is cached in SQLite keyed by sha256(model, messages, params, run).
Re-running an audit therefore costs nothing and returns identical results,
which makes every reported number reproducible. `run` lets the stability
check ask the same question several times on purpose.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import threading
import time
from collections import deque
from pathlib import Path

DEFAULT_MODEL = os.environ.get("DPDP_LENS_MODEL", "gpt-4o-mini")
DEFAULT_EMBED = os.environ.get("DPDP_LENS_EMBED_MODEL", "text-embedding-3-small")
OPENROUTER_URL = "https://openrouter.ai/api/v1"
TPM_LIMIT = int(os.environ.get("DPDP_LENS_TPM", "28000"))


# Dollars per 1 million tokens (input, output), from OpenAI's price page on 23 Dec 2026.
PRICES = {"gpt-4o-mini": (0.15, 0.60), "gpt-4o": (2.50, 10.00), "text-embedding-3-small": (0.02, 0.0)}
# The program stops before its total spending, over all runs, can pass this limit.
BUDGET_USD = float(os.environ.get("DPDP_LENS_BUDGET_USD", "2.00"))


class BudgetExceeded(RuntimeError):
    """The next question could cost more than the money that is left."""


def cost(model: str, tokens_in: int, tokens_out: int = 0) -> float:
    """Price of one request in dollars."""
    if model not in PRICES:
        raise ValueError(f"No price known for {model}. Add it to PRICES in llm.py first.")
    price_in, price_out = PRICES[model]
    return (tokens_in * price_in + tokens_out * price_out) / 1_000_000


def parse_json(raw: str) -> dict:
    """Read the AI's answer as a dictionary. Small models often wrap it in ```json ... ```; remove that first."""
    text = re.sub(r"^\s*```(?:json)?|```\s*$", "", raw)
    try:
        value = json.loads(text)
    except json.JSONDecodeError:
        value = None
    # Anything else is kept as it is, and the audit reports "unclear".
    return value if isinstance(value, dict) else {"_parse_error": raw}


class LLM:
    """Sends questions to the model. Remembers every answer, retries on network errors and respects the speed limit."""

    def __init__(self, cache_path: str | Path = "data/cache.sqlite", model: str = DEFAULT_MODEL,
                 embed_model: str = DEFAULT_EMBED, tpm_limit: int = TPM_LIMIT, client=None,
                 budget: float = BUDGET_USD):
        self.model = model
        self.embed_model = embed_model
        self.tpm_limit = tpm_limit
        self._client = client
        self.budget = budget
        Path(cache_path).parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(str(cache_path), check_same_thread=False, timeout=30)
        self._db.execute("CREATE TABLE IF NOT EXISTS cache (key TEXT PRIMARY KEY, value TEXT, created REAL)")
        self._db.execute("CREATE TABLE IF NOT EXISTS spending (time REAL, model TEXT, dollars REAL)")
        self._lock = threading.Lock()
        self._window: deque[tuple[float, int]] = deque()
        self.stats = {"calls": 0, "cache_hits": 0, "prompt_tokens": 0, "completion_tokens": 0}

    @property
    def client(self):
        if self._client is None:
            from openai import OpenAI
            key = os.environ.get("OPENROUTER_API_KEY")
            # OpenRouter understands the same requests as OpenAI; only the address and the key are different.
            self._client = OpenAI(base_url=OPENROUTER_URL, api_key=key) if key else OpenAI()
        return self._client

    @staticmethod
    def _service_name(model: str) -> str:
        """OpenRouter puts the company in front of the model name: openai/gpt-4o-mini."""
        return f"openai/{model}" if os.environ.get("OPENROUTER_API_KEY") else model

    # ------------------------------------------------------------ cache
    def _get(self, key: str):
        """Look up an earlier answer."""
        with self._lock:
            row = self._db.execute("SELECT value FROM cache WHERE key=?", (key,)).fetchone()
        return json.loads(row[0]) if row else None

    def _put(self, key: str, value) -> None:
        """Save an answer."""
        with self._lock:
            self._db.execute("INSERT OR REPLACE INTO cache VALUES (?,?,?)", (key, json.dumps(value), time.time()))
            self._db.commit()

    @staticmethod
    def _key(*parts) -> str:
        """A fingerprint of the question; the same question always gives the same key."""
        return hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()

    # ----------------------------------------------------------- budget
    def spent(self) -> float:
        """Dollars spent so far, over all runs."""
        with self._lock:
            return self._db.execute("SELECT COALESCE(SUM(dollars), 0) FROM spending").fetchone()[0]

    def _check_budget(self, highest_cost: float) -> None:
        """Stop before a request that could pass the limit."""
        if self.spent() + highest_cost > self.budget:
            raise BudgetExceeded(f"Stopped: ${self.spent():.2f} of the ${self.budget:.2f} limit is used.")

    def _record_cost(self, model: str, dollars: float) -> None:
        """Remember what a request cost."""
        with self._lock:
            self._db.execute("INSERT INTO spending VALUES (?,?,?)", (time.time(), model, dollars))
            self._db.commit()

    # --------------------------------------------------------- throttle
    def _throttle(self, est_tokens: int) -> None:
        """Wait if we would send more tokens per minute than our account allows."""
        while True:
            with self._lock:                       # several policies may be audited at the same time
                now = time.time()
                while self._window and now - self._window[0][0] > 60:
                    self._window.popleft()
                used = sum(t for _, t in self._window)
                if used + est_tokens <= self.tpm_limit or not self._window:
                    self._window.append((now, est_tokens))
                    return
                wait = max(0.5, 60 - (now - self._window[0][0]))
            time.sleep(wait)

    def _retry(self, fn):
        """Try again up to 6 times, waiting longer each time, if the network or the server fails."""
        import openai
        delay = 2.0
        for attempt in range(6):
            try:
                return fn()
            except (openai.RateLimitError, openai.APIConnectionError, openai.APITimeoutError,
                    openai.InternalServerError):
                if attempt == 5:
                    raise
                time.sleep(delay)
                delay = min(delay * 2, 60)

    # ------------------------------------------------------------- calls
    def chat_json(self, system: str, user: str, *, temperature: float = 0.0, run: int = 0,
                  max_tokens: int = 700) -> dict:
        """Ask one question and return the answer as a dictionary. Uses the saved answer if there is one."""
        key = self._key("chat", self.model, system, user, temperature, max_tokens, run)
        cached = self._get(key)
        if cached is not None:
            self.stats["cache_hits"] += 1
            return parse_json(cached["_parse_error"]) if "_parse_error" in cached else cached
        est = (len(system) + len(user)) // 3 + max_tokens
        self._check_budget(cost(self.model, est, max_tokens))
        self._throttle(est)
        resp = self._retry(lambda: self.client.chat.completions.create(
            model=self._service_name(self.model), temperature=temperature, max_tokens=max_tokens,
            response_format={"type": "json_object"},
            seed=run,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        ))
        if not resp.choices:                        # OpenRouter reports some failures this way
            raise RuntimeError("The AI service sent an empty answer. Try again.")
        self.stats["calls"] += 1
        if resp.usage:
            self.stats["prompt_tokens"] += resp.usage.prompt_tokens
            self.stats["completion_tokens"] += resp.usage.completion_tokens
            self._record_cost(self.model, cost(self.model, resp.usage.prompt_tokens, resp.usage.completion_tokens))
        raw = resp.choices[0].message.content or "{}"
        value = parse_json(raw)
        self._put(key, value)
        return value

    def embed(self, texts: list[str]) -> list[list[float]]:
        """Turn texts into lists of numbers (vectors) that represent their meaning."""
        out: list[list[float] | None] = [None] * len(texts)
        missing = []
        for i, t in enumerate(texts):
            cached = self._get(self._key("embed", self.embed_model, t))
            if cached is not None:
                out[i] = cached
                self.stats["cache_hits"] += 1
            else:
                missing.append(i)
        for start in range(0, len(missing), 64):
            batch = missing[start:start + 64]
            est = sum(len(texts[i]) for i in batch) // 3
            self._check_budget(cost(self.embed_model, est))
            self._throttle(est)
            resp = self._retry(lambda: self.client.embeddings.create(
                model=self._service_name(self.embed_model), input=[texts[i] for i in batch]))
            self.stats["calls"] += 1
            self._record_cost(self.embed_model, cost(self.embed_model, resp.usage.total_tokens if resp.usage else est))
            for i, item in zip(batch, resp.data):
                out[i] = item.embedding
                self._put(self._key("embed", self.embed_model, texts[i]), item.embedding)
        return out  # type: ignore[return-value]
