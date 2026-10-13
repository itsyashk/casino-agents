"""Thin Anthropic API wrapper shared by the LLM brains.

Adds the cost controls: per-session call cap, a response cache keyed by the exact
prompt (so the same observation never pays twice), prompt caching on the frozen
rules prompt, and a running token/cost counter. Returns None instead of raising
whenever the API is unavailable, so brains can fall back to an offline action.
"""
import hashlib
import json
import os
from pathlib import Path

QUICK = "claude-haiku-5-5"   # cheap tier: analysts
DEEP = "claude-sonnet-5-5"   # expensive tier: decisions

# USD per 1M tokens: (input, output, cache read, cache write 5-min).
PRICES = {
    QUICK: (0.10, 0.50, 0.01, 0.125),
    DEEP: (2.00, 10.00, 0.20, 2.50),
}

SPEND = {"calls": 0, "cache_hits": 0, "usd": 0.0}  # process-wide, all brains
_RESPONSES: dict[str, dict] = {}                  # process-wide response cache


def _api_key() -> str | None:
    """ANTHROPIC_API_KEY from the environment, else from the repo-root .env (never printed)."""
    if os.environ.get("ANTHROPIC_API_KEY"):
        return os.environ["ANTHROPIC_API_KEY"]
    env = Path(__file__).resolve().parents[2] / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            name, _, value = line.partition("=")
            if name.strip() == "ANTHROPIC_API_KEY" and value.strip():
                return value.strip().strip('"').strip("'")
    return None


class LLMClient:
    def __init__(self, max_calls_per_session: int = 100):
        self.max_calls = max_calls_per_session
        self.session_calls = 0
        self.usage = {"calls": 0, "cache_hits": 0, "input": 0, "output": 0,
                      "cache_read": 0, "cache_write": 0, "usd": 0.0}
        self.last_error = ""
        self._client = None
        key = _api_key()
        if key:
            try:
                import anthropic
                self._client = anthropic.Anthropic(api_key=key, timeout=60.0, max_retries=1)
            except Exception as e:  # SDK missing or broken: stay offline
                self.last_error = type(e).__name__

    @property
    def online(self) -> bool:
        return self._client is not None

    def new_session(self) -> None:
        self.session_calls = 0

    def ask(self, model: str, system: str, user: str, schema: dict,
            effort: str = "low", max_tokens: int = 4000) -> dict | None:
        """One JSON-schema-constrained call. Returns the parsed dict, or None (offline / cap / error)."""
        self.last_error = ""
        key = hashlib.sha256(json.dumps([model, system, user, schema, effort]).encode()).hexdigest()
        if key in _RESPONSES:
            self.usage["cache_hits"] += 1
            SPEND["cache_hits"] += 1
            return _RESPONSES[key]
        if not self.online:
            self.last_error = "no API key"
            return None
        if self.session_calls >= self.max_calls:
            self.last_error = "call cap"
            return None

        import anthropic
        self.session_calls += 1
        try:
            r = self._client.messages.create(
                model=model,
                max_tokens=max_tokens,
                system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
                messages=[{"role": "user", "content": user}],
                output_config={"effort": effort, "format": {"type": "json_schema", "schema": schema}},
            )
        except anthropic.AuthenticationError:
            self._client = None  # bad key: stop trying for the rest of the run
            self.last_error = "auth failed"
            return None
        except anthropic.APIError as e:  # rate limit, 5xx, network, timeout, bad request
            self.last_error = type(e).__name__
            return None

        self._count(model, r.usage)
        if r.stop_reason != "end_turn":  # refusal / max_tokens: no usable JSON
            self.last_error = f"stop_reason={r.stop_reason}"
            return None
        text = next((b.text for b in r.content if b.type == "text"), "")
        try:
            out = json.loads(text)
        except json.JSONDecodeError:
            self.last_error = "bad JSON"
            return None
        _RESPONSES[key] = out
        return out

    def _count(self, model: str, u) -> None:
        p_in, p_out, p_read, p_write = PRICES.get(model, PRICES[DEEP])
        read = u.cache_read_input_tokens or 0
        write = u.cache_creation_input_tokens or 0
        usd = (u.input_tokens * p_in + u.output_tokens * p_out + read * p_read + write * p_write) / 1e6
        for k, v in (("calls", 1), ("input", u.input_tokens), ("output", u.output_tokens),
                     ("cache_read", read), ("cache_write", write), ("usd", usd)):
            self.usage[k] += v
        SPEND["calls"] += 1
        SPEND["usd"] += usd
