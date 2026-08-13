"""OpenAI-compatible chat client for the model gateway (OmniRoute-equivalent).

The gateway is the OpenHands Agent Server (`http://localhost:60000/v1`), which is
OpenAI-compatible and does all actual model/provider routing (spec Rule 2: do not
reinvent OmniRoute — our layer only selects roles/models and calls the gateway).
"""

from __future__ import annotations

import json
import logging
import random
import re
import time
from dataclasses import dataclass, field

import httpx

from app.config.settings import settings

logger = logging.getLogger(__name__)


@dataclass
class ChatResult:
    content: str
    model: str
    usage: dict = field(default_factory=dict)
    finish_reason: str = ""
    raw: dict = field(default_factory=dict)


class LLMClientError(Exception):
    pass


def _parse_sse_chat(text: str) -> dict:
    """Best-effort reconstruction of a chat.completion object from an SSE stream."""
    chunks: list[dict] = []
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("data:"):
            continue
        payload = line[5:].strip()
        if payload == "[DONE]":
            break
        try:
            chunks.append(json.loads(payload))
        except json.JSONDecodeError:
            continue
    if not chunks:
        raise LLMClientError("gateway returned an empty stream")
    final: dict = {"model": "", "choices": [], "usage": {}}
    content_parts: list[str] = []
    for chunk in chunks:
        model = chunk.get("model")
        if model and model != "omniroute":
            final["model"] = model
        usage = chunk.get("usage")
        if isinstance(usage, dict):
            final["usage"] = usage
        for choice in chunk.get("choices", []):
            delta = choice.get("delta", {})
            content = delta.get("content")
            if content:
                content_parts.append(content)
            if choice.get("finish_reason"):
                final["finish_reason"] = choice["finish_reason"]
    final["choices"] = [{"index": 0, "message": {"role": "assistant", "content": "".join(content_parts)}, "finish_reason": final.get("finish_reason", "")}]
    return final


class LLMClient:
    """Minimal OpenAI-compatible chat completions client."""

    def __init__(
        self,
        base_url: str | None = None,
        api_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> None:
        self.base_url = (base_url or settings.llm_base_url).rstrip("/")
        self.api_key = api_key if api_key is not None else settings.llm_api_key
        self.timeout = timeout if timeout is not None else settings.llm_timeout
        self.max_retries = max_retries if max_retries is not None else settings.llm_max_retries

    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}

    def chat(
        self,
        messages: list[dict],
        model: str | None = None,
        max_tokens: int | None = None,
        temperature: float = 0.2,
        response_format: dict | None = None,
        stream: bool = True,
    ) -> ChatResult:
        model = model or settings.llm_model
        payload: dict = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "stream": stream,
        }
        if max_tokens is not None:
            payload["max_tokens"] = max_tokens
        if response_format is not None:
            payload["response_format"] = response_format

        last_error: Exception | None = None
        for attempt in range(self.max_retries):
            try:
                with httpx.Client(timeout=self.timeout) as client:
                    resp = client.post(
                        f"{self.base_url}/chat/completions",
                        headers=self._headers(),
                        json=payload,
                    )
                if resp.status_code == 200:
                    if "text/event-stream" in resp.headers.get("content-type", ""):
                        data = _parse_sse_chat(resp.text)
                    else:
                        data = resp.json()
                    choice = data["choices"][0]
                    message = choice.get("message", {})
                    content = message.get("content") or message.get("reasoning_content") or ""
                    return ChatResult(
                        content=content,
                        model=data.get("model") or model,
                        usage=data.get("usage", {}),
                        finish_reason=choice.get("finish_reason", ""),
                        raw=data,
                    )
                body = resp.text[:500]
                logger.warning("gateway HTTP %s attempt %s: %s", resp.status_code, attempt + 1, body)
                
                # Non-retryable HTTP status (4xx except 429) - fail immediately
                if 400 <= resp.status_code < 500 and resp.status_code != 429:
                    raise LLMClientError(f"gateway HTTP {resp.status_code}: {body}")
                
                # Retryable status (5xx, 429) - raise exception to trigger retry
                raise LLMClientError(f"RETRYABLE gateway HTTP {resp.status_code}: {body}")
                    
            except (httpx.HTTPError, LLMClientError) as exc:
                # If it's a 4xx error from httpx directly (if using raise_for_status, which we don't)
                # or a 4xx error we raised as LLMClientError.
                if isinstance(exc, LLMClientError) and "RETRYABLE" not in str(exc):
                    # This was a non-retryable error we raised explicitly, re-raise it
                    raise exc
                elif isinstance(exc, httpx.HTTPError):
                    # Check for 4xx status in attached response
                    resp = getattr(exc, "response", None)
                    if resp is not None and 400 <= resp.status_code < 500 and resp.status_code != 429:
                        raise exc
                    # Check if it's a retryable transport error
                    if not isinstance(exc, (httpx.ConnectError, httpx.TimeoutException, httpx.RemoteProtocolError)):
                        raise exc
                
                # If we get here, it's a retryable error
                logger.warning("gateway error (attempt %s): %s", attempt + 1, exc)
                last_error = exc
            
            # Backoff and Jitter
            if attempt < self.max_retries - 1:
                sleep_time = (2 ** attempt) + random.uniform(0, 1)
                logger.info(
                    "Retryable error, backing off...",
                    extra={
                        "attempt": attempt + 1,
                        "sleep_time": f"{sleep_time:.2f}s",
                        "model": model,
                    },
                )
                time.sleep(sleep_time)
        
        raise LLMClientError(f"LLM call failed after {self.max_retries} attempts: {last_error}")

    def chat_json(self, *args, **kwargs) -> dict:
        """Ask the model for strict JSON; tolerate fences and surrounding prose."""
        result = self.chat(*args, **kwargs)
        content = result.content.strip()
        if content.startswith("```"):
            content = content.strip("`")
            if content.startswith("json"):
                content = content[4:]
        content = content.strip()
        candidates = [content]
        match = re.search(r"\{.*\}", content, re.DOTALL)
        if match:
            candidates.append(match.group(0))
        for candidate in candidates:
            try:
                return json.loads(candidate)
            except json.JSONDecodeError:
                continue
        raise LLMClientError(f"model returned non-JSON output: {content[:200]}")


_client: LLMClient | None = None


def get_client() -> LLMClient:
    global _client
    if _client is None:
        _client = LLMClient()
    return _client
