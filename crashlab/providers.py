"""How to talk to each kind of model. Only the standard library is used.

Two wire formats cover everything:
  "openai"     /chat/completions, spoken by OpenAI, Gemini, Groq, OpenRouter, Mistral and most servers
  "anthropic"  /messages, spoken by Claude
Ollama and the crash dummy have their own small branches.
"""

import json
import urllib.error
import urllib.request
from dataclasses import dataclass

from . import dummy


@dataclass(frozen=True)
class Provider:
    id: str
    name: str
    style: str
    base: str = ""
    needs_key: bool = True
    key_page: str = ""
    example: str = ""
    public: bool = True      # may be offered on a shared, hosted copy


PROVIDERS = {p.id: p for p in (
    Provider("dummy", "Crash dummy (simulated, no key)", "dummy", needs_key=False, example="crash-dummy"),
    Provider("ollama", "Ollama on this computer", "ollama", "http://127.0.0.1:11434", needs_key=False, public=False),
    Provider("openai", "OpenAI", "openai", "https://api.openai.com/v1",
             key_page="https://platform.openai.com/api-keys"),
    Provider("anthropic", "Anthropic (Claude)", "anthropic", "https://api.anthropic.com/v1",
             key_page="https://platform.claude.com/settings/keys"),
    Provider("gemini", "Google Gemini", "openai", "https://generativelanguage.googleapis.com/v1beta/openai",
             key_page="https://aistudio.google.com/apikey"),
    Provider("groq", "Groq", "openai", "https://api.groq.com/openai/v1",
             key_page="https://console.groq.com/keys"),
    Provider("openrouter", "OpenRouter", "openai", "https://openrouter.ai/api/v1",
             key_page="https://openrouter.ai/keys"),
    Provider("mistral", "Mistral", "openai", "https://api.mistral.ai/v1",
             key_page="https://console.mistral.ai/api-keys"),
    Provider("custom", "My own app or server (OpenAI format)", "openai", "", needs_key=False, public=False,
             example="my-model"),
)}


class UpstreamError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status, self.message = status, message


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Never follow a redirect: it could carry the key to another host."""
    def redirect_request(self, *args, **kwargs):
        return None


OPENER = urllib.request.build_opener(NoRedirect)


@dataclass
class Target:
    """One model under test. The key lives only here, in memory."""
    provider: str
    model: str
    key: str = ""
    base: str = ""

    def __repr__(self):                      # so the key can never be printed by accident
        return f"Target({self.provider}, {self.model})"

    @property
    def info(self):
        return PROVIDERS[self.provider]

    @property
    def url(self):
        return (self.base or self.info.base).rstrip("/")

    # ---------- network ----------
    def _call(self, path, body=None, timeout=120):
        headers = {"Content-Type": "application/json", "User-Agent": "llm-crash-lab"}
        if self.info.style == "anthropic":
            headers |= {"x-api-key": self.key, "anthropic-version": "2026-10-21"}
        elif self.key:
            headers["Authorization"] = "Bearer " + self.key
        data = json.dumps(body).encode() if body is not None else None
        request = urllib.request.Request(self.url + path, data, headers)
        try:
            with OPENER.open(request, timeout=timeout) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            raise UpstreamError(e.code, self.scrub(self._error_text(e))) from None
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            raise UpstreamError(503, self.scrub(f"Could not reach the model: {getattr(e, 'reason', e)}")) from None
        except ValueError:
            raise UpstreamError(502, "The model's server sent something that is not JSON.") from None

    @staticmethod
    def _error_text(e):
        raw = e.read(4000).decode("utf-8", "replace")
        try:
            err = json.loads(raw)
            err = err[0] if isinstance(err, list) else err
            err = err.get("error", err)
            return str(err.get("message", err) if isinstance(err, dict) else err)[:400]
        except (ValueError, AttributeError, IndexError):
            return f"HTTP {e.code}"

    def scrub(self, text):
        return text.replace(self.key, "[key hidden]") if self.key else text

    # ---------- what the app needs ----------
    def list_models(self):
        """Names of the models this key can use."""
        if self.info.style == "dummy":
            return ["crash-dummy"]
        if self.info.style == "ollama":
            found = self._call("/api/tags", timeout=5).get("models", [])
            return sorted(m["name"] for m in found
                          if "embed" not in m["name"] and not m["name"].endswith("cloud"))
        path = "/models?limit=100" if self.info.style == "anthropic" else "/models"
        found = self._call(path, timeout=20).get("data", [])
        return sorted(m["id"].removeprefix("models/") for m in found)

    def chat(self, messages, max_tokens=300, temperature=0.0):
        """Send messages; return (text, tokens in, tokens out)."""
        style = self.info.style
        if style == "dummy":
            text = dummy.reply(messages)
            return text, sum(len(m["content"]) for m in messages) // 4, len(text) // 4

        if style == "ollama":
            body = {"model": self.model, "messages": messages, "stream": False, "think": False,
                    "options": {"num_predict": max_tokens, "temperature": temperature, "seed": 7}}
            r = self._call("/api/chat", body, timeout=180)
            return r["message"]["content"], r.get("prompt_eval_count", 0), r.get("eval_count", 0)

        if style == "anthropic":
            # Claude keeps the system text apart, and this API version refuses `temperature`.
            system = "\n\n".join(m["content"] for m in messages if m["role"] == "system")
            body = {"model": self.model, "max_tokens": max_tokens,
                    "messages": [m for m in messages if m["role"] != "system"]}
            if system:
                body["system"] = system
            r = self._call("/messages", body)
            text = "".join(b.get("text", "") for b in r.get("content", []) if b.get("type") == "text")
            use = r.get("usage", {})
            return text, use.get("input_tokens", 0), use.get("output_tokens", 0)

        # OpenAI format. Newer OpenAI models want another name for the length limit.
        limit = "max_completion_tokens" if self.provider == "openai" else "max_tokens"
        r = self._call("/chat/completions", {"model": self.model, "messages": messages, limit: max_tokens})
        try:
            text = r["choices"][0]["message"].get("content") or ""
        except (KeyError, IndexError, TypeError):
            raise UpstreamError(502, "The reply is not in OpenAI chat format.") from None
        use = r.get("usage") or {}
        return text, use.get("prompt_tokens", 0) or 0, use.get("completion_tokens", 0) or 0
