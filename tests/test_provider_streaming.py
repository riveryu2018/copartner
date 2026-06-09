import json

from team_agent.provider import OpenAICompatibleProvider


class StreamingResponse:
    """Small requests response double for OpenAI-compatible SSE chunks."""

    def __init__(self, lines):
        """Store raw SSE lines returned by iter_lines()."""
        self.lines = lines

    def raise_for_status(self):
        """Match requests.Response without raising."""
        return None

    def iter_lines(self, decode_unicode=False):
        """Yield configured SSE lines."""
        for line in self.lines:
            yield line if decode_unicode else line.encode("utf-8")


class RecordingSession:
    """Requests session double that records proxy inheritance settings."""

    instances = []

    def __init__(self):
        """Create a session with requests' default trust_env value."""
        self.trust_env = True
        self.closed = False
        self.calls = []
        self.instances.append(self)

    def post(self, url, **kwargs):
        """Record the request and return a minimal streaming response."""
        self.calls.append({"url": url, "kwargs": kwargs, "trust_env": self.trust_env})
        return StreamingResponse(["data: [DONE]"])

    def close(self):
        """Record that the provider closed the short-lived session."""
        self.closed = True


def sse_chunk(delta, *, finish_reason=None, model="test-model"):
    """Build one OpenAI-compatible chat.completion.chunk SSE line."""
    return "data: " + json.dumps(
        {
            "model": model,
            "choices": [{"delta": delta, "finish_reason": finish_reason}],
        },
    )


def test_openai_provider_posts_without_inheriting_environment_proxies(test_config, monkeypatch):
    RecordingSession.instances.clear()
    monkeypatch.setattr("team_agent.provider.requests.Session", RecordingSession)

    provider = OpenAICompatibleProvider(test_config)
    provider._post("https://example.test/v1/chat/completions", json={"stream": True})

    session = RecordingSession.instances[0]
    assert session.calls[0]["trust_env"] is False


def test_openai_provider_streams_content_deltas_and_final_response(test_config, monkeypatch):
    requests = []

    def fake_post(url, **kwargs):
        requests.append({"url": url, "payload": kwargs["json"], "stream": kwargs["stream"]})
        return StreamingResponse(
            [
                sse_chunk({"role": "assistant"}),
                sse_chunk({"content": "你"}),
                sse_chunk({"content": "好"}),
                sse_chunk({}, finish_reason="stop"),
                "data: [DONE]",
            ],
        )

    monkeypatch.setattr("team_agent.provider.OpenAICompatibleProvider._post", staticmethod(fake_post))
    provider = OpenAICompatibleProvider(test_config)

    events = list(
        provider.stream_complete(
            model="test-model",
            messages=[{"role": "user", "content": "你好"}],
            tools=[],
        ),
    )

    assert requests[0]["stream"] is True
    assert requests[0]["payload"]["stream"] is True
    assert [event["type"] for event in events] == ["assistant_delta", "assistant_delta", "assistant_complete"]
    assert [event["content"] for event in events[:2]] == ["你", "好"]
    assert events[-1]["response"]["message"]["content"] == "你好"
    assert events[-1]["response"]["finish_reason"] == "stop"


def test_openai_provider_streams_reasoning_content_deltas(test_config, monkeypatch):
    def fake_post(url, **kwargs):
        return StreamingResponse(
            [
                sse_chunk({"reasoning_content": "思考"}),
                sse_chunk({"reasoning_content": "中", "content": "答"}),
                sse_chunk({"content": "案"}),
                "data: [DONE]",
            ],
        )

    monkeypatch.setattr("team_agent.provider.OpenAICompatibleProvider._post", staticmethod(fake_post))
    provider = OpenAICompatibleProvider(test_config)

    events = list(
        provider.stream_complete(
            model="test-model",
            messages=[{"role": "user", "content": "问题"}],
            tools=[],
        ),
    )

    assert [event["type"] for event in events] == [
        "reasoning_delta",
        "reasoning_delta",
        "assistant_delta",
        "assistant_delta",
        "assistant_complete",
    ]
    assert [event["content"] for event in events[:2]] == ["思考", "中"]
    assert events[-1]["response"]["message"]["reasoning_content"] == "思考中"
    assert events[-1]["response"]["reasoning_content"] == "思考中"


def test_openai_provider_aggregates_streaming_tool_call_deltas(test_config, monkeypatch):
    def fake_post(url, **kwargs):
        return StreamingResponse(
            [
                sse_chunk(
                    {
                        "tool_calls": [
                            {
                                "index": 0,
                                "id": "call_1",
                                "type": "function",
                                "function": {"name": "private_memory_read", "arguments": "{\"query\""},
                            },
                        ],
                    },
                ),
                sse_chunk(
                    {
                        "tool_calls": [
                            {
                                "index": 0,
                                "function": {"arguments": ":\"支付\"}"},
                            },
                        ],
                    },
                    finish_reason="tool_calls",
                ),
                "data: [DONE]",
            ],
        )

    monkeypatch.setattr("team_agent.provider.OpenAICompatibleProvider._post", staticmethod(fake_post))
    provider = OpenAICompatibleProvider(test_config)

    events = list(
        provider.stream_complete(
            model="test-model",
            messages=[{"role": "user", "content": "查记忆"}],
            tools=[],
        ),
    )

    response = events[-1]["response"]
    assert events == [{"type": "assistant_complete", "response": response}]
    assert response["finish_reason"] == "tool_calls"
    assert response["message"]["tool_calls"] == [
        {
            "id": "call_1",
            "type": "function",
            "function": {"name": "private_memory_read", "arguments": "{\"query\":\"支付\"}"},
        },
    ]
