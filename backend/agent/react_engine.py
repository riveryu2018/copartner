# backend/agent/react_engine.py
import json
from typing import List, Dict, Any, Callable, Optional
from backend.agent.llm_client import LLMClient
from backend.agent.tools import tool_read, tool_write, tool_bash
from backend.config import MAX_REACT_ROUNDS


def get_tool_definitions() -> List[Dict[str, Any]]:
    """获取工具定义（OpenAI function calling 格式）"""
    return [
        {
            "type": "function",
            "function": {
                "name": "read",
                "description": "Read a file from workspace",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "path": {
                            "type": "string",
                            "description": "Path to the file relative to workspace"
                        }
                    },
                    "required": ["path"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "write",
                "description": "Write content to a file in workspace",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "path": {
                            "type": "string",
                            "description": "Path to the file relative to workspace"
                        },
                        "content": {
                            "type": "string",
                            "description": "Content to write to the file"
                        }
                    },
                    "required": ["path", "content"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "bash",
                "description": "Execute a bash command in workspace directory",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "command": {
                            "type": "string",
                            "description": "Bash command to execute"
                        }
                    },
                    "required": ["command"]
                }
            }
        }
    ]


def execute_tool(agent_id: str, tool_name: str, tool_args: Dict[str, Any]) -> Dict[str, Any]:
    """执行工具调用

    Args:
        agent_id: Agent ID
        tool_name: 工具名称
        tool_args: 工具参数

    Returns:
        工具执行结果
    """
    if tool_name == "read":
        return tool_read(agent_id, tool_args["path"])
    elif tool_name == "write":
        return tool_write(agent_id, tool_args["path"], tool_args["content"])
    elif tool_name == "bash":
        return tool_bash(agent_id, tool_args["command"])
    else:
        return {"success": False, "error": f"未知工具: {tool_name}"}


def react_loop(
    agent_id: str,
    system_prompt: str,
    messages: List[Dict[str, str]],
    llm_client: LLMClient,
    max_rounds: int = None,
    on_tool_call: Optional[Callable[[int, str, Dict[str, Any]], None]] = None,
    on_tool_result: Optional[Callable[[int, str, Dict[str, Any]], None]] = None,
    on_reasoning_delta: Optional[Callable[[int, str], None]] = None,
    on_answer_delta: Optional[Callable[[int, str], None]] = None,
) -> Dict[str, Any]:
    """执行 ReAct 循环

    Args:
        agent_id: Agent ID
        system_prompt: System prompt
        messages: 消息历史
        llm_client: LLM 客户端
        max_rounds: 最大循环轮数

    Returns:
        {
            "success": bool,
            "final_response": str,
            "rounds": int,
            "tool_calls": List[Dict],
            "error": str | None
        }
    """
    if max_rounds is None:
        max_rounds = MAX_REACT_ROUNDS

    # 构建完整消息（包含 system）
    full_messages = [{"role": "system", "content": system_prompt}] + messages
    tools = get_tool_definitions()
    tool_calls_history = []
    rounds = 0

    try:
        while rounds < max_rounds:
            rounds += 1
            streamed_answer = False

            try:
                stream_events = llm_client.stream_chat_completion(full_messages, tools=tools)
                completed_message = None
                finish_reason = None

                for event in stream_events:
                    event_type = event.get("type")
                    event_round = event.get("round_index", rounds)
                    if event_type == "reasoning_delta":
                        delta = event.get("delta", "")
                        if delta and on_reasoning_delta:
                            on_reasoning_delta(event_round, delta)
                    elif event_type == "answer_delta":
                        delta = event.get("delta", "")
                        if delta:
                            streamed_answer = True
                            if on_answer_delta:
                                on_answer_delta(event_round, delta)
                    elif event_type == "message_completed":
                        completed_message = event.get("message") or {}
                        finish_reason = event.get("finish_reason")

                if completed_message is None:
                    return {
                        "success": False,
                        "final_response": "",
                        "rounds": rounds,
                        "tool_calls": tool_calls_history,
                        "streamed_answer": streamed_answer,
                        "error": "流式响应缺少完成消息"
                    }

                message = completed_message
                finish_reason = finish_reason or "stop"
            except NotImplementedError:
                response = llm_client.chat_completion(full_messages, tools=tools)
                choice = response["choices"][0]
                message = choice["message"]
                finish_reason = choice["finish_reason"]
                streamed_answer = False

            # 如果是普通回复（没有工具调用）
            if finish_reason == "stop":
                return {
                    "success": True,
                    "final_response": message.get("content", "") or "",
                    "rounds": rounds,
                    "tool_calls": tool_calls_history,
                    "streamed_answer": streamed_answer,
                    "error": None
                }

            # 如果是工具调用
            if finish_reason == "tool_calls" and "tool_calls" in message:
                # 将 assistant 消息加入历史
                full_messages.append(message)

                # 执行所有工具调用
                for tool_call in message["tool_calls"]:
                    tool_id = tool_call["id"]
                    tool_name = tool_call["function"]["name"]
                    tool_args_str = tool_call["function"]["arguments"]

                    # 解析参数
                    try:
                        tool_args = json.loads(tool_args_str)
                    except json.JSONDecodeError:
                        tool_args = {}

                    if on_tool_call:
                        on_tool_call(rounds, tool_name, tool_args)

                    # 执行工具
                    tool_result = execute_tool(agent_id, tool_name, tool_args)

                    if on_tool_result:
                        on_tool_result(rounds, tool_name, tool_result)

                    # 记录工具调用
                    tool_calls_history.append({
                        "tool": tool_name,
                        "args": tool_args,
                        "result": tool_result
                    })

                    # 将工具结果加入消息历史
                    tool_message = {
                        "role": "tool",
                        "tool_call_id": tool_id,
                        "content": json.dumps(tool_result, ensure_ascii=False)
                    }
                    full_messages.append(tool_message)

                # 继续下一轮
                continue

            # 其他情况（如 length）
            return {
                "success": False,
                "final_response": "",
                "rounds": rounds,
                "tool_calls": tool_calls_history,
                "streamed_answer": streamed_answer,
                "error": f"未预期的 finish_reason: {finish_reason}"
            }

        # 超过最大轮数
        return {
            "success": False,
            "final_response": "",
            "rounds": rounds,
            "tool_calls": tool_calls_history,
            "streamed_answer": False,
            "error": f"超过最大轮数限制（{max_rounds}）"
        }

    except Exception as e:
        return {
            "success": False,
            "final_response": "",
            "rounds": rounds,
            "tool_calls": tool_calls_history,
            "streamed_answer": False,
            "error": f"执行失败: {str(e)}"
        }
