"""llm.py -- a tiny, dependency-free chat client returning parsed JSON.

Backends (FOOLPROOF_LLM_API):
  ollama  (default)  POST {url}/api/chat       -- the Ollama in the AiSOC stack (localhost:11434)
  openai             POST {url}/v1/chat/completions -- LiteLLM gateway, vLLM, or a hosted provider

    FOOLPROOF_LLM_URL     default http://localhost:11434
    FOOLPROOF_LLM_MODEL   default llama3.2:3b-instruct-q4_K_M  (Foundation-Sec-8B is a drop-in upgrade)
    FOOLPROOF_LLM_API_KEY optional bearer token (openai mode)

The model is treated as UNTRUSTED: this client only transports and parses. Nothing here
decides anything; see agents.py for validation, grounding and the verdict matrix.
"""
from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.request
from typing import Any


class LLMError(Exception):
    pass


def extract_json(text: str) -> dict[str, Any]:
    """First JSON object in `text`, tolerating code fences and chatter around it."""
    t = text.strip()
    fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", t, re.S)
    if fence:
        t = fence.group(1)
    try:
        v = json.loads(t)
    except json.JSONDecodeError:
        start = t.find("{")
        if start < 0:
            raise LLMError("no JSON object in model output") from None
        depth, in_str, esc = 0, False, False
        for i in range(start, len(t)):
            c = t[i]
            if in_str:
                esc = (c == "\\") and not esc
                if c == '"' and not esc:
                    in_str = False
                continue
            if c == '"':
                in_str = True
            elif c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    try:
                        v = json.loads(t[start:i + 1])
                        break
                    except json.JSONDecodeError as e:
                        raise LLMError(f"invalid JSON: {e}") from None
        else:
            raise LLMError("unterminated JSON object in model output")
    if not isinstance(v, dict):
        raise LLMError("model output JSON is not an object")
    return v


class LLMClient:
    def __init__(self, url: str | None = None, model: str | None = None, api: str | None = None,
                 api_key: str | None = None, timeout: float = 180.0) -> None:
        self.url = (url or os.environ.get("FOOLPROOF_LLM_URL", "http://localhost:11434")).rstrip("/")
        self.model = model or os.environ.get("FOOLPROOF_LLM_MODEL", "llama3.2:3b-instruct-q4_K_M")
        self.api = (api or os.environ.get("FOOLPROOF_LLM_API", "ollama")).lower()
        self.api_key = api_key or os.environ.get("FOOLPROOF_LLM_API_KEY", "")
        self.timeout = timeout

    def _post(self, path: str, body: dict) -> dict:
        h = {"Content-Type": "application/json"}
        if self.api_key:
            h["Authorization"] = f"Bearer {self.api_key}"
        req = urllib.request.Request(self.url + path, data=json.dumps(body).encode(), headers=h, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            raise LLMError(f"HTTP {e.code}: {e.read().decode()[:160]}") from None
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            raise LLMError(f"cannot reach {self.url}: {e}") from None

    def chat_json(self, system: str, user: str, *, max_tokens: int = 700) -> tuple[dict[str, Any], dict[str, Any]]:
        """-> (parsed JSON object, meta). Raises LLMError. temperature is pinned to 0."""
        t0 = time.time()
        msgs = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        if self.api == "ollama":
            d = self._post("/api/chat", {"model": self.model, "messages": msgs, "stream": False, "format": "json",
                                         "options": {"temperature": 0, "num_predict": max_tokens}})
            text = (d.get("message") or {}).get("content", "")
        else:
            d = self._post("/v1/chat/completions", {"model": self.model, "messages": msgs, "temperature": 0,
                                                    "max_tokens": max_tokens,
                                                    "response_format": {"type": "json_object"}})
            text = (((d.get("choices") or [{}])[0]).get("message") or {}).get("content", "")
        return extract_json(text), {"model": self.model, "seconds": round(time.time() - t0, 1), "raw_chars": len(text)}


def from_env() -> LLMClient:
    return LLMClient()
