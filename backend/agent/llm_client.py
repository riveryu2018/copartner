# backend/agent/llm_client.py
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional, Iterator
from backend.config import OPENAI_API_KEY, OPENAI_BASE_URL, OPENAI_MODEL


class LLMClient(ABC):
    """LLM 客户端抽象接口"""

    @abstractmethod
    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """调用 LLM 进行对话补全

        Args:
            messages: OpenAI messages 格式的消息列表
            tools: OpenAI tools 格式的工具定义列表

        Returns:
            OpenAI chat completion response 格式的响应
        """
        pass

    def stream_chat_completion(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]] = None
    ) -> Iterator[Dict[str, Any]]:
        """流式调用 LLM，产出规范化事件。默认实现表示不支持流式。"""
        raise NotImplementedError


class OpenAIClient(LLMClient):
    """OpenAI 客户端实现"""

    def __init__(self, api_key: str = None, base_url: str = None, model: str = None):
        from openai import OpenAI

        self.api_key = api_key or OPENAI_API_KEY
        self.base_url = base_url or OPENAI_BASE_URL
        self.model = model or OPENAI_MODEL
        self.client = OpenAI(api_key=self.api_key, base_url=self.base_url)

    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """调用 OpenAI API 进行对话补全"""
        kwargs = {
            "model": self.model,
            "messages": messages,
            "extra_body": {"thinking": {"type": "enabled"}},
        }

        if tools:
            kwargs["tools"] = tools

        response = self.client.chat.completions.create(**kwargs)

        # 转换为字典格式
        return response.model_dump()

    def stream_chat_completion(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]] = None
    ) -> Iterator[Dict[str, Any]]:
        """流式调用 OpenAI-compatible API，规范化 reasoning/content/tool 事件。"""
        kwargs = {
            "model": self.model,
            "messages": messages,
            "stream": True,
            "extra_body": {"thinking": {"type": "enabled"}},
        }
        if tools:
            kwargs["tools"] = tools

        content_parts: List[str] = []
        reasoning_parts: List[str] = []
        tool_call_chunks: Dict[int, Dict[str, Any]] = {}
        finish_reason = None

        for chunk in self.client.chat.completions.create(**kwargs):
            data = chunk.model_dump() if hasattr(chunk, "model_dump") else chunk
            choice = data.get("choices", [{}])[0]
            finish_reason = choice.get("finish_reason") or finish_reason
            delta = choice.get("delta") or {}

            reasoning_delta = delta.get("reasoning_content")
            if reasoning_delta:
                reasoning_parts.append(reasoning_delta)
                yield {"type": "reasoning_delta", "delta": reasoning_delta}

            content_delta = delta.get("content")
            if content_delta:
                content_parts.append(content_delta)
                yield {"type": "answer_delta", "delta": content_delta}

            for tool_delta in delta.get("tool_calls") or []:
                index = tool_delta.get("index", 0)
                existing = tool_call_chunks.setdefault(index, {
                    "id": tool_delta.get("id", ""),
                    "type": tool_delta.get("type", "function"),
                    "function": {"name": "", "arguments": ""},
                })
                if tool_delta.get("id"):
                    existing["id"] = tool_delta["id"]
                if tool_delta.get("type"):
                    existing["type"] = tool_delta["type"]
                fn_delta = tool_delta.get("function") or {}
                if fn_delta.get("name"):
                    existing["function"]["name"] += fn_delta["name"]
                if fn_delta.get("arguments"):
                    existing["function"]["arguments"] += fn_delta["arguments"]

        message: Dict[str, Any] = {
            "role": "assistant",
            "content": "".join(content_parts) or None,
        }
        if reasoning_parts:
            message["reasoning_content"] = "".join(reasoning_parts)
        if tool_call_chunks:
            message["tool_calls"] = [tool_call_chunks[index] for index in sorted(tool_call_chunks)]

        yield {
            "type": "message_completed",
            "message": message,
            "finish_reason": finish_reason or "stop",
        }


class MockLLMClient(LLMClient):
    """Mock LLM 客户端，用于测试"""

    def __init__(self):
        self.call_count = 0
        self.last_messages = None
        self.last_tools = None
        self.mock_responses = []
        self.current_response_index = 0

    def set_mock_response(self, response: Dict[str, Any]):
        """设置单个 mock 响应"""
        self.mock_responses = [response]
        self.current_response_index = 0

    def set_mock_responses(self, responses: List[Dict[str, Any]]):
        """设置多个 mock 响应序列"""
        self.mock_responses = responses
        self.current_response_index = 0

    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """返回 mock 响应"""
        self.call_count += 1
        self.last_messages = messages
        self.last_tools = tools

        if not self.mock_responses:
            # 默认响应
            return {
                "id": "mock-chat-id",
                "object": "chat.completion",
                "created": 1234567890,
                "model": "mock-model",
                "choices": [{
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": "Mock response"
                    },
                    "finish_reason": "stop"
                }]
            }

        # 返回预设的响应
        response = self.mock_responses[self.current_response_index]
        if self.current_response_index < len(self.mock_responses) - 1:
            self.current_response_index += 1

        return response
