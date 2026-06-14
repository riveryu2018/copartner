# backend/tests/test_react_engine.py
import pytest
import json
from backend.agent.react_engine import get_tool_definitions, execute_tool, react_loop
from backend.agent.llm_client import MockLLMClient
from backend.agent.tools import get_agent_workspace


def test_get_tool_definitions():
    """测试获取工具定义"""
    tools = get_tool_definitions()

    assert len(tools) == 3
    assert tools[0]["function"]["name"] == "read"
    assert tools[1]["function"]["name"] == "write"
    assert tools[2]["function"]["name"] == "bash"


def test_execute_tool_read(temp_db):
    """测试执行 read 工具"""
    agent_id = "agent_test_exec_read"
    workspace = get_agent_workspace(agent_id)
    test_file = workspace / "test.txt"
    test_file.write_text("Test content", encoding="utf-8")

    result = execute_tool(agent_id, "read", {"path": "test.txt"})

    assert result["success"] is True
    assert result["content"] == "Test content"


def test_execute_tool_write(temp_db):
    """测试执行 write 工具"""
    agent_id = "agent_test_exec_write"

    result = execute_tool(agent_id, "write", {"path": "output.txt", "content": "New content"})

    assert result["success"] is True

    workspace = get_agent_workspace(agent_id)
    assert (workspace / "output.txt").read_text() == "New content"


def test_execute_tool_bash(temp_db):
    """测试执行 bash 工具"""
    agent_id = "agent_test_exec_bash"

    result = execute_tool(agent_id, "bash", {"command": "echo 'Hello'"})

    assert result["success"] is True
    assert "Hello" in result["output"]


def test_execute_tool_unknown(temp_db):
    """测试执行未知工具"""
    result = execute_tool("agent_test", "unknown_tool", {})

    assert result["success"] is False
    assert "未知工具" in result["error"]


def test_react_loop_direct_response(temp_db):
    """测试直接回复（无工具调用）"""
    agent_id = "agent_test_react_direct"
    mock_client = MockLLMClient()

    # Mock 响应：直接回复
    mock_client.set_mock_response({
        "id": "test-id",
        "object": "chat.completion",
        "created": 1234567890,
        "model": "mock-model",
        "choices": [{
            "index": 0,
            "message": {
                "role": "assistant",
                "content": "直接回复内容"
            },
            "finish_reason": "stop"
        }]
    })

    result = react_loop(
        agent_id=agent_id,
        system_prompt="你是助手",
        messages=[{"role": "user", "content": "Hello"}],
        llm_client=mock_client
    )

    assert result["success"] is True
    assert result["final_response"] == "直接回复内容"
    assert result["rounds"] == 1
    assert len(result["tool_calls"]) == 0
    assert result["error"] is None


def test_react_loop_single_tool_call(temp_db):
    """测试单次工具调用"""
    agent_id = "agent_test_react_single"
    workspace = get_agent_workspace(agent_id)
    test_file = workspace / "data.txt"
    test_file.write_text("File data", encoding="utf-8")

    mock_client = MockLLMClient()

    # 设置两轮响应：第一轮工具调用，第二轮最终回复
    mock_client.set_mock_responses([
        {
            "id": "call-1",
            "object": "chat.completion",
            "created": 1111111,
            "model": "mock-model",
            "choices": [{
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": None,
                    "tool_calls": [{
                        "id": "call_abc",
                        "type": "function",
                        "function": {
                            "name": "read",
                            "arguments": '{"path": "data.txt"}'
                        }
                    }]
                },
                "finish_reason": "tool_calls"
            }]
        },
        {
            "id": "final",
            "object": "chat.completion",
            "created": 2222222,
            "model": "mock-model",
            "choices": [{
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": "文件内容是: File data"
                },
                "finish_reason": "stop"
            }]
        }
    ])

    result = react_loop(
        agent_id=agent_id,
        system_prompt="你是助手",
        messages=[{"role": "user", "content": "读取 data.txt"}],
        llm_client=mock_client
    )

    assert result["success"] is True
    assert result["final_response"] == "文件内容是: File data"
    assert result["rounds"] == 2
    assert len(result["tool_calls"]) == 1
    assert result["tool_calls"][0]["tool"] == "read"
    assert result["tool_calls"][0]["result"]["content"] == "File data"


def test_react_loop_multiple_tool_calls(temp_db):
    """测试多次工具调用"""
    agent_id = "agent_test_react_multiple"
    mock_client = MockLLMClient()

    # 第一轮：write，第二轮：read，第三轮：最终回复
    mock_client.set_mock_responses([
        {
            "id": "call-1",
            "object": "chat.completion",
            "created": 1111111,
            "model": "mock-model",
            "choices": [{
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": None,
                    "tool_calls": [{
                        "id": "call_write",
                        "type": "function",
                        "function": {
                            "name": "write",
                            "arguments": '{"path": "note.txt", "content": "Hello"}'
                        }
                    }]
                },
                "finish_reason": "tool_calls"
            }]
        },
        {
            "id": "call-2",
            "object": "chat.completion",
            "created": 2222222,
            "model": "mock-model",
            "choices": [{
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": None,
                    "tool_calls": [{
                        "id": "call_read",
                        "type": "function",
                        "function": {
                            "name": "read",
                            "arguments": '{"path": "note.txt"}'
                        }
                    }]
                },
                "finish_reason": "tool_calls"
            }]
        },
        {
            "id": "final",
            "object": "chat.completion",
            "created": 3333333,
            "model": "mock-model",
            "choices": [{
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": "完成：写入并读取了文件"
                },
                "finish_reason": "stop"
            }]
        }
    ])

    result = react_loop(
        agent_id=agent_id,
        system_prompt="你是助手",
        messages=[{"role": "user", "content": "创建并读取 note.txt"}],
        llm_client=mock_client
    )

    assert result["success"] is True
    assert result["rounds"] == 3
    assert len(result["tool_calls"]) == 2
    assert result["tool_calls"][0]["tool"] == "write"
    assert result["tool_calls"][1]["tool"] == "read"


def test_react_loop_max_rounds_exceeded(temp_db):
    """测试超过最大轮数"""
    agent_id = "agent_test_react_max"
    mock_client = MockLLMClient()

    # 一直返回工具调用，永不停止
    mock_client.set_mock_response({
        "id": "loop",
        "object": "chat.completion",
        "created": 1111111,
        "model": "mock-model",
        "choices": [{
            "index": 0,
            "message": {
                "role": "assistant",
                "content": None,
                "tool_calls": [{
                    "id": "call_loop",
                    "type": "function",
                    "function": {
                        "name": "bash",
                        "arguments": '{"command": "echo test"}'
                    }
                }]
            },
            "finish_reason": "tool_calls"
        }]
    })

    result = react_loop(
        agent_id=agent_id,
        system_prompt="你是助手",
        messages=[{"role": "user", "content": "Test"}],
        llm_client=mock_client,
        max_rounds=3
    )

    assert result["success"] is False
    assert "超过最大轮数" in result["error"]
    assert result["rounds"] == 3
    assert len(result["tool_calls"]) == 3


def test_react_loop_tool_execution_error(temp_db):
    """测试工具执行错误时继续运行"""
    agent_id = "agent_test_react_error"
    mock_client = MockLLMClient()

    # 第一轮：尝试读取不存在的文件，第二轮：最终回复
    mock_client.set_mock_responses([
        {
            "id": "call-1",
            "object": "chat.completion",
            "created": 1111111,
            "model": "mock-model",
            "choices": [{
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": None,
                    "tool_calls": [{
                        "id": "call_fail",
                        "type": "function",
                        "function": {
                            "name": "read",
                            "arguments": '{"path": "nonexistent.txt"}'
                        }
                    }]
                },
                "finish_reason": "tool_calls"
            }]
        },
        {
            "id": "final",
            "object": "chat.completion",
            "created": 2222222,
            "model": "mock-model",
            "choices": [{
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": "文件不存在"
                },
                "finish_reason": "stop"
            }]
        }
    ])

    result = react_loop(
        agent_id=agent_id,
        system_prompt="你是助手",
        messages=[{"role": "user", "content": "读取文件"}],
        llm_client=mock_client
    )

    assert result["success"] is True
    assert result["rounds"] == 2
    assert len(result["tool_calls"]) == 1
    assert result["tool_calls"][0]["result"]["success"] is False


def test_react_loop_emits_tool_callbacks(temp_db):
    """ReAct 执行工具时应同步通知调用和结果阶段。"""
    agent_id = "agent_test_react_callbacks"
    workspace = get_agent_workspace(agent_id)
    (workspace / "memory.md").write_text("Callback memory", encoding="utf-8")
    mock_client = MockLLMClient()
    mock_client.set_mock_responses([
        {
            "id": "call-1",
            "object": "chat.completion",
            "created": 1111111,
            "model": "mock-model",
            "choices": [{
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": None,
                    "tool_calls": [{
                        "id": "call_read",
                        "type": "function",
                        "function": {"name": "read", "arguments": '{"path": "memory.md"}'},
                    }],
                },
                "finish_reason": "tool_calls",
            }],
        },
        {
            "id": "final",
            "object": "chat.completion",
            "created": 2222222,
            "model": "mock-model",
            "choices": [{
                "index": 0,
                "message": {"role": "assistant", "content": "读取完成"},
                "finish_reason": "stop",
            }],
        },
    ])
    events = []

    result = react_loop(
        agent_id=agent_id,
        system_prompt="你是助手",
        messages=[{"role": "user", "content": "读取 memory.md"}],
        llm_client=mock_client,
        on_tool_call=lambda round_index, name, args: events.append(("call", round_index, name, args)),
        on_tool_result=lambda round_index, name, result: events.append(("result", round_index, name, result)),
    )

    assert result["success"] is True
    assert events[0] == ("call", 1, "read", {"path": "memory.md"})
    assert events[1][0:3] == ("result", 1, "read")
    assert events[1][3]["success"] is True


class StreamingMockLLMClient(MockLLMClient):
    def __init__(self, stream_events):
        super().__init__()
        self.stream_events = stream_events
        self.current_stream_index = 0

    def stream_chat_completion(self, messages, tools=None):
        self.call_count += 1
        self.last_messages = messages
        self.last_tools = tools
        if self.stream_events and isinstance(self.stream_events[0], list):
            events = self.stream_events[self.current_stream_index]
            if self.current_stream_index < len(self.stream_events) - 1:
                self.current_stream_index += 1
        else:
            events = self.stream_events
        for event in events:
            yield event


def test_react_loop_streams_reasoning_and_answer_deltas(temp_db):
    """真实流式 reasoning_content 应广播为 thinking_delta，content 应广播为 answer_delta。"""
    client = StreamingMockLLMClient([
        {"type": "reasoning_delta", "delta": "先判断问题。", "round_index": 1},
        {"type": "answer_delta", "delta": "最终", "round_index": 1},
        {"type": "answer_delta", "delta": "回复", "round_index": 1},
        {"type": "message_completed", "message": {"role": "assistant", "content": "最终回复"}, "finish_reason": "stop", "round_index": 1},
    ])
    reasoning = []
    answers = []

    result = react_loop(
        agent_id="agent_test_stream_reasoning",
        system_prompt="你是助手",
        messages=[{"role": "user", "content": "Hello"}],
        llm_client=client,
        on_reasoning_delta=lambda round_index, delta: reasoning.append((round_index, delta)),
        on_answer_delta=lambda round_index, delta: answers.append((round_index, delta)),
    )

    assert result["success"] is True
    assert result["final_response"] == "最终回复"
    assert result["streamed_answer"] is True
    assert reasoning == [(1, "先判断问题。")]
    assert answers == [(1, "最终"), (1, "回复")]


def test_react_loop_does_not_emit_fake_reasoning_without_reasoning_content(temp_db):
    """没有 reasoning_content 时不应广播前端可见的伪思考状态。"""
    client = StreamingMockLLMClient([
        {"type": "answer_delta", "delta": "直接回复", "round_index": 1},
        {"type": "message_completed", "message": {"role": "assistant", "content": "直接回复"}, "finish_reason": "stop", "round_index": 1},
    ])
    reasoning = []

    result = react_loop(
        agent_id="agent_test_stream_no_reasoning",
        system_prompt="你是助手",
        messages=[{"role": "user", "content": "Hello"}],
        llm_client=client,
        on_reasoning_delta=lambda round_index, delta: reasoning.append((round_index, delta)),
    )

    assert result["success"] is True
    assert result["final_response"] == "直接回复"
    assert result["streamed_answer"] is True
    assert reasoning == []


def test_react_loop_streaming_tool_callbacks_still_use_real_tool_events(temp_db):
    """流式工具调用仍应只通过真实 tool_call/tool_result 事件展示。"""
    agent_id = "agent_test_stream_tool"
    workspace = get_agent_workspace(agent_id)
    (workspace / "memory.md").write_text("真实记忆", encoding="utf-8")
    client = StreamingMockLLMClient([
        [{
            "type": "message_completed",
            "message": {
                "role": "assistant",
                "content": None,
                "tool_calls": [{
                    "id": "call_read",
                    "type": "function",
                    "function": {"name": "read", "arguments": '{"path": "memory.md"}'},
                }],
            },
            "finish_reason": "tool_calls",
            "round_index": 1,
        }],
        [
            {"type": "answer_delta", "delta": "读取完成", "round_index": 2},
            {"type": "message_completed", "message": {"role": "assistant", "content": "读取完成"}, "finish_reason": "stop", "round_index": 2},
        ],
    ])
    tool_events = []

    result = react_loop(
        agent_id=agent_id,
        system_prompt="你是助手",
        messages=[{"role": "user", "content": "读取 memory.md"}],
        llm_client=client,
        on_tool_call=lambda round_index, name, args: tool_events.append(("call", round_index, name, args)),
        on_tool_result=lambda round_index, name, result: tool_events.append(("result", round_index, name, result)),
    )

    assert result["success"] is True
    assert result["final_response"] == "读取完成"
    assert tool_events[0] == ("call", 1, "read", {"path": "memory.md"})
    assert tool_events[1][0:3] == ("result", 1, "read")
    assert tool_events[1][3]["content"] == "真实记忆"
