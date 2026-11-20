"""Thin Anthropic API wrapper shared by the LLM brains.

Adds the cost controls: per-session call cap, a response cache keyed by the exact
prompt (so the same observation never pays twice), prompt caching on the frozen
rules prompt, and a running token/cost counter. Returns None instead of raising
whenever the API is unavailable, so brains can fall back to an offline action.

Backend: the Anthropic API by default. With LLM_BACKEND=claude-cli it calls `claude -p`
instead, which runs on the logged-in Claude subscription (any API key is stripped, so it
never bills one). Opt-in, so the casino window doesn't use up the plan by accident.
"""
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from types import SimpleNamespace

QUICK = "claude-haiku-5-5"   # cheap tier: analysts
DEEP = "claude-sonnet-5-5"   # expensive tier: decisions

# USD per 1M tokens: (input, output, cache read, cache write 5-min).
PRICES = {
    QUICK: (0.10, 0.50, 0.01, 0.125),
    DEEP: (2.00, 10.00, 0.20, 2.50),
}

SPEND = {"calls": 0, "cache_hits": 0, "usd": 0.0}  # process-wide, all brains
_RESPONSES: dict[str, dict] = {}                  # process-wide response cache
CACHE = True                                      # False: every call is a fresh sample (runs that need independent seeds)

# Empty working folder for `claude -p`: no CLAUDE.md, project memory or project settings to leak in.
CLI_DIR = Path(tempfile.gettempdir()) / "casino_agents_llm"
# Anything that would route `claude -p` to a billed API or cloud provider instead of the subscription.
PAID_ENV = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL",
            "CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX", "CLAUDE_CODE_USE_FOUNDRY")


def _setting(name: str) -> str | None:
    """`name` from the environment, else from the repo-root .env (never printed)."""
    if os.environ.get(name):
        return os.environ[name]
    env = Path(__file__).resolve().parents[2] / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            key, _, value = line.partition("=")
            if key.strip() == name and value.strip():
                return value.strip().strip('"').strip("'")
    return None


def _api_key() -> str | None:
    return _setting("ANTHROPIC_API_KEY")


class LLMClient:
    def __init__(self, max_calls_per_session: int = 100):
        self.max_calls = max_calls_per_session
        self.session_calls = 0
        self.usage = {"calls": 0, "cache_hits": 0, "input": 0, "output": 0,
                      "cache_read": 0, "cache_write": 0, "usd": 0.0}
        self.last_error = ""
        self._client = None
        self._cli = None
        key = _api_key()
        if _setting("LLM_BACKEND") == "claude-cli":
            self._cli = shutil.which("claude")
            if not self._cli:
                self.last_error = "claude CLI not found"
        elif key:
            try:
                import anthropic
                self._client = anthropic.Anthropic(api_key=key, timeout=60.0, max_retries=1)
            except Exception as e:  # SDK missing or broken: stay offline
                self.last_error = type(e).__name__

    @property
    def online(self) -> bool:
        return self._client is not None or self._cli is not None

    def new_session(self) -> None:
        self.session_calls = 0

    def ask(self, model: str, system: str, user: str, schema: dict,
            effort: str = "low", max_tokens: int = 4000) -> dict | None:
        """One JSON-schema-constrained call. Returns the parsed dict, or None (offline / cap / error)."""
        self.last_error = ""
        key = hashlib.sha256(json.dumps([model, system, user, schema, effort]).encode()).hexdigest()
        if CACHE and key in _RESPONSES:
            self.usage["cache_hits"] += 1
            SPEND["cache_hits"] += 1
            return _RESPONSES[key]
        if model.startswith("ollama:"):
            return self._ask_ollama(key, model[7:], system, user, schema)
        if model.startswith("llamacpp:"):
            return self._ask_llamacpp(key, system, user, schema)
        if not self.online:
            self.last_error = "no API key"
            return None
        if self.session_calls >= self.max_calls:
            self.last_error = "call cap"
            return None
        if self._cli:
            return self._ask_cli(key, model, system, user, schema, effort)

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

    def _ask_cli(self, key: str, model: str, system: str, user: str, schema: dict,
                 effort: str) -> dict | None:
        """Same call through `claude -p` on the subscription. No max_tokens flag; tools are off."""
        self.session_calls += 1
        CLI_DIR.mkdir(exist_ok=True)
        env = {k: v for k, v in os.environ.items() if k not in PAID_ENV}
        cmd = [self._cli, "-p", "--model", model, "--system-prompt", system, "--tools", "",
               "--setting-sources", "local", "--strict-mcp-config", "--disable-slash-commands",
               "--no-session-persistence", "--effort", effort,
               "--output-format", "json", "--json-schema", json.dumps(schema)]
        try:
            p = subprocess.run(cmd, input=user, capture_output=True, text=True, encoding="utf-8",
                               cwd=CLI_DIR, env=env, timeout=180)
            r = json.loads(p.stdout)
        except (subprocess.TimeoutExpired, json.JSONDecodeError) as e:  # hung, or not logged in
            self.last_error = type(e).__name__
            return None
        out = r.get("structured_output")
        if r.get("is_error") or not isinstance(out, dict):  # usage limit, refusal, bad JSON
            self.last_error = r.get("api_error_status") or r.get("subtype") or "no structured output"
            return None
        u = r.get("usage", {})
        self._count(model, SimpleNamespace(**{k: u.get(k, 0) for k in (
            "input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")}))
        _RESPONSES[key] = out
        return out

    def _ask_ollama(self, key: str, model: str, system: str, user: str, schema: dict) -> dict | None:
        """Same call to a local open-weight model on an Ollama server (OLLAMA_URL, default localhost). Free."""
        import urllib.request
        # small context and a 10-min keep-alive: the server is a shared lab machine, so free its RAM after us
        body = {"model": model, "stream": False, "think": False, "format": schema, "keep_alive": "10m",
                "options": {"temperature": 1.0, "num_ctx": 8192},
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        url = (_setting("OLLAMA_URL") or "http://localhost:11434") + "/api/chat"
        req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                out = json.loads(json.loads(r.read())["message"]["content"])
        except Exception as e:  # server down, timeout, bad JSON
            self.last_error = type(e).__name__
            return None
        if not isinstance(out, dict) or not set(schema.get("required", [])) <= out.keys():
            self.last_error = "schema not followed"
            return None
        self.usage["calls"] += 1
        _RESPONSES[key] = out
        return out

    def _ask_llamacpp(self, key: str, system: str, user: str, schema: dict) -> dict | None:
        """Same call to a llama-server (llama.cpp, OpenAI-compatible) at LLAMA_URL, default http://127.0.0.1:8091. Free.
        Reply is forced into the schema; temperature 0.7, top-p 0.95 (the slot-bench setting); no seed, so every call is a fresh sample."""
        import urllib.request
        body = {"messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                "temperature": 0.7, "top_p": 0.95, "max_tokens": 400,
                "response_format": {"type": "json_schema", "json_schema": {"name": "reply", "strict": True, "schema": schema}}}
        req = urllib.request.Request((_setting("LLAMA_URL") or "http://127.0.0.1:8091") + "/v1/chat/completions",
                                     json.dumps(body).encode(), {"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                out = json.loads(json.loads(r.read())["choices"][0]["message"]["content"])
        except Exception as e:  # server down, timeout, cut-off or bad JSON
            self.last_error = type(e).__name__
            return None
        if not isinstance(out, dict) or not set(schema.get("required", [])) <= out.keys():
            self.last_error = "schema not followed"
            return None
        self.usage["calls"] += 1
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
