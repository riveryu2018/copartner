"""Chat provider clients for OpenAI-compatible completions."""

from __future__ import annotations

import json
from abc import ABC, abstractmethod
from collections.abc import Iterator
from typing import Any

import requests

from team_agent.config import AppConfig


class ChatProvider(ABC):
    """Abstract Chat Completions provider used by the ReAct runtime."""

    @abstractmethod
    def complete(
        self,
        *,
        model: str,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Return a normalized assistant completion dictionary."""

    def stream_complete(
        self,
        *,
        model: str,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> Iterator[dict[str, Any]]:
        """Yield streaming events and a final normalized assistant response."""
        response = self.complete(model=model, messages=messages, tools=tools)
        content = response["message"].get("content")
        if content:
            yield {"type": "assistant_delta", "content": content}
        yield {"type": "assistant_complete", "response": response}


class OpenAICompatibleProvider(ChatProvider):
    """Minimal OpenAI-compatible Chat Completions HTTP client."""

    def __init__(self, config: AppConfig, timeout_seconds: int = 60) -> None:
        """Create a provider using application Provider configuration."""
        self.config = config
        self.timeout_seconds = timeout_seconds
        self.session = requests.Session()
        self.session.trust_env = False

    def complete(
        self,
        *,
        model: str,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """POST one Chat Completions request and normalize the first choice.

        The request body is intentionally conservative for compatibility with
        OpenAI-like providers that reject unknown fields.
        """
        url = f"{self.config.provider_base_url.rstrip('/')}/chat/completions"
        payload: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "tools": tools,
            "tool_choice": "auto",
        }
        if self.config.provider_send_parallel_tool_calls:
            payload["parallel_tool_calls"] = True

        headers = {
            "Authorization": f"Bearer {self.config.provider_api_key}",
            "Content-Type": "application/json",
        }
        last_error: Exception | None = None
        for _attempt in range(2):
            try:
                response = self._post(
                    url,
                    headers=headers,
                    json=payload,
                    timeout=self.timeout_seconds,
                )
                response.raise_for_status()
                return self._normalize_response(response.json())
            except requests.RequestException as exc:
                last_error = exc
        if last_error is not None:
            raise last_error
        raise RuntimeError("provider request failed")

    def stream_complete(
        self,
        *,
        model: str,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> Iterator[dict[str, Any]]:
        """POST a streaming Chat Completions request and yield MVP events."""
        url = f"{self.config.provider_base_url.rstrip('/')}/chat/completions"
        payload: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "tools": tools,
            "tool_choice": "auto",
            "stream": True,
        }
        if self.config.provider_send_parallel_tool_calls:
            payload["parallel_tool_calls"] = True

        headers = {
            "Authorization": f"Bearer {self.config.provider_api_key}",
            "Content-Type": "application/json",
        }
        response = self._post(
            url,
            headers=headers,
            json=payload,
            timeout=self.timeout_seconds,
            stream=True,
        )
        response.raise_for_status()
        yield from self._iter_stream_response(response)

    def _post(self, url: str, **kwargs: Any) -> requests.Response:
        """POST without inheriting process proxy settings from the host shell."""
        return self.session.post(url, **kwargs)

    @staticmethod
    def _normalize_response(data: dict[str, Any]) -> dict[str, Any]:
        """Normalize an OpenAI-compatible response without rewriting message fields."""
        choices = data.get("choices") or []
        if not choices:
            raise ValueError("provider response contained no choices")
        choice = choices[0]
        message = dict(choice.get("message") or {})
        return {
            "message": message,
            "model": data.get("model"),
            "finish_reason": choice.get("finish_reason"),
            "usage": data.get("usage"),
            "reasoning_content": message.get("reasoning_content"),
        }

    @staticmethod
    def _iter_stream_response(response: Any) -> Iterator[dict[str, Any]]:
        """Aggregate OpenAI-compatible SSE chunks into a final response."""
        content_parts: list[str] = []
        reasoning_parts: list[str] = []
        tool_call_parts: dict[int, dict[str, Any]] = {}
        finish_reason: str | None = None
        model: str | None = None
        for raw_line in response.iter_lines(decode_unicode=True):
            if not raw_line:
                continue
            line = str(raw_line)
            if not line.startswith("data:"):
                continue
            data = line.removeprefix("data:").strip()
            if data == "[DONE]":
                break
            chunk = json.loads(data)
            model = chunk.get("model") or model
            choice = (chunk.get("choices") or [{}])[0]
            finish_reason = choice.get("finish_reason") or finish_reason
            delta = choice.get("delta") or {}
            reasoning_content = delta.get("reasoning_content")
            if reasoning_content:
                reasoning_parts.append(reasoning_content)
                yield {"type": "reasoning_delta", "content": reasoning_content}
            content = delta.get("content")
            if content:
                content_parts.append(content)
                yield {"type": "assistant_delta", "content": content}
            for tool_delta in delta.get("tool_calls") or []:
                index = int(tool_delta.get("index", 0))
                current = tool_call_parts.setdefault(
                    index,
                    {"id": "", "type": "function", "function": {"name": "", "arguments": ""}},
                )
                if tool_delta.get("id"):
                    current["id"] = tool_delta["id"]
                if tool_delta.get("type"):
                    current["type"] = tool_delta["type"]
                function_delta = tool_delta.get("function") or {}
                function = current.setdefault("function", {"name": "", "arguments": ""})
                if function_delta.get("name"):
                    function["name"] = function_delta["name"]
                if function_delta.get("arguments"):
                    function["arguments"] = str(function.get("arguments") or "") + function_delta["arguments"]

        reasoning = "".join(reasoning_parts) or None
        message = {"role": "assistant", "content": "".join(content_parts)}
        if reasoning is not None:
            message["reasoning_content"] = reasoning
        if tool_call_parts:
            message["tool_calls"] = [tool_call_parts[index] for index in sorted(tool_call_parts)]
        yield {
            "type": "assistant_complete",
            "response": {
                "message": message,
                "model": model,
                "finish_reason": finish_reason,
                "usage": None,
                "reasoning_content": reasoning,
            },
        }


class MockChatProvider(ChatProvider):
    """Queue-backed provider for deterministic runtime tests."""

    def __init__(self, responses: list[dict[str, Any]]) -> None:
        """Create a mock provider returning fixed assistant responses in order."""
        self.responses = list(responses)
        self.requests: list[dict[str, Any]] = []
        self.call_count = 0

    def complete(
        self,
        *,
        model: str,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Return the next queued assistant response."""
        self.requests.append({"model": model, "messages": messages, "tools": tools})
        self.call_count += 1
        if not self.responses:
            raise RuntimeError("mock provider response queue exhausted")
        response = dict(self.responses.pop(0))
        message = dict(response.get("message") or response)
        message.setdefault("role", "assistant")
        return {
            "message": message,
            "model": response.get("model", model),
            "finish_reason": response.get("finish_reason"),
            "usage": response.get("usage"),
            "reasoning_content": message.get("reasoning_content"),
        }
