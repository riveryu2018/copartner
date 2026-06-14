# backend/tests/test_llm_client.py
import pytest
from backend.agent.llm_client import LLMClient, OpenAIClient, MockLLMClient


def test_mock_client_default_response():
    """测试 MockLLMClient 默认响应"""
    client = MockLLMClient()

    messages = [{"role": "user", "content": "Hello"}]
    response = client.chat_completion(messages)

    assert response["object"] == "chat.completion"
    assert response["choices"][0]["message"]["content"] == "Mock response"
    assert client.call_count == 1
    assert client.last_messages == messages


def test_mock_client_custom_response():
    """测试设置自定义 mock 响应"""
    client = MockLLMClient()

    custom_response = {
        "id": "custom-id",
        "object": "chat.completion",
        "created": 9999999,
        "model": "custom-model",
        "choices": [{
            "index": 0,
            "message": {
                "role": "assistant",
                "content": "Custom response"
            },
            "finish_reason": "stop"
        }]
    }

    client.set_mock_response(custom_response)

    messages = [{"role": "user", "content": "Test"}]
    response = client.chat_completion(messages)

    assert response["id"] == "custom-id"
    assert response["choices"][0]["message"]["content"] == "Custom response"


def test_mock_client_tool_call_response():
    """测试 mock 工具调用响应"""
    client = MockLLMClient()

    tool_call_response = {
        "id": "tool-call-id",
        "object": "chat.completion",
        "created": 1234567890,
        "model": "mock-model",
        "choices": [{
            "index": 0,
            "message": {
                "role": "assistant",
                "content": None,
                "tool_calls": [{
                    "id": "call_123",
                    "type": "function",
                    "function": {
                        "name": "read",
                        "arguments": '{"path": "test.txt"}'
                    }
                }]
            },
            "finish_reason": "tool_calls"
        }]
    }

    client.set_mock_response(tool_call_response)

    tools = [{
        "type": "function",
        "function": {
            "name": "read",
            "description": "Read a file",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"}
                }
            }
        }
    }]

    messages = [{"role": "user", "content": "Read test.txt"}]
    response = client.chat_completion(messages, tools=tools)

    assert response["choices"][0]["finish_reason"] == "tool_calls"
    assert response["choices"][0]["message"]["tool_calls"][0]["function"]["name"] == "read"
    assert client.last_tools == tools


def test_mock_client_multiple_responses():
    """测试多轮对话的 mock 响应序列"""
    client = MockLLMClient()

    responses = [
        {
            "id": "resp-1",
            "object": "chat.completion",
            "created": 1111111,
            "model": "mock-model",
            "choices": [{
                "index": 0,
                "message": {"role": "assistant", "content": "First response"},
                "finish_reason": "stop"
            }]
        },
        {
            "id": "resp-2",
            "object": "chat.completion",
            "created": 2222222,
            "model": "mock-model",
            "choices": [{
                "index": 0,
                "message": {"role": "assistant", "content": "Second response"},
                "finish_reason": "stop"
            }]
        }
    ]

    client.set_mock_responses(responses)

    # 第一次调用
    resp1 = client.chat_completion([{"role": "user", "content": "First"}])
    assert resp1["choices"][0]["message"]["content"] == "First response"

    # 第二次调用
    resp2 = client.chat_completion([{"role": "user", "content": "Second"}])
    assert resp2["choices"][0]["message"]["content"] == "Second response"

    # 第三次调用（超出序列，返回最后一个）
    resp3 = client.chat_completion([{"role": "user", "content": "Third"}])
    assert resp3["choices"][0]["message"]["content"] == "Second response"

    assert client.call_count == 3


def test_mock_client_tracks_call_history():
    """测试 MockLLMClient 记录调用历史"""
    client = MockLLMClient()

    messages1 = [{"role": "user", "content": "First message"}]
    client.chat_completion(messages1)

    assert client.call_count == 1
    assert client.last_messages == messages1

    messages2 = [{"role": "user", "content": "Second message"}]
    client.chat_completion(messages2)

    assert client.call_count == 2
    assert client.last_messages == messages2


def test_llm_client_is_abstract():
    """测试 LLMClient 是抽象类"""
    with pytest.raises(TypeError):
        LLMClient()

