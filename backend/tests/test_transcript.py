# backend/tests/test_transcript.py
import pytest
import json
from backend.agent.transcript import save_transcript, load_transcript, list_transcripts
from backend.agent.tools import get_agent_workspace


def test_save_transcript(temp_db):
    """测试保存 transcript"""
    agent_id = "agent_test_save"
    session_id = "sess_123"
    turn_id = "turn_001"

    filepath = save_transcript(
        agent_id=agent_id,
        session_id=session_id,
        turn_id=turn_id,
        user_message="用户消息",
        system_prompt="System prompt",
        messages_history=[{"role": "user", "content": "Hello"}],
        tool_calls=[{"tool": "read", "args": {"path": "test.txt"}, "result": {"success": True}}],
        final_response="最终回复",
        rounds=2,
        success=True,
        error=None
    )

    # 验证文件存在
    assert filepath.exists()
    assert filepath.name == "sess_123_turn_001.json"

    # 验证文件内容
    content = json.loads(filepath.read_text(encoding="utf-8"))
    assert content["agent_id"] == agent_id
    assert content["session_id"] == session_id
    assert content["turn_id"] == turn_id
    assert content["user_message"] == "用户消息"
    assert content["final_response"] == "最终回复"
    assert content["rounds"] == 2
    assert content["success"] is True
    assert content["error"] is None


def test_save_transcript_with_error(temp_db):
    """测试保存失败的 transcript"""
    agent_id = "agent_test_error"

    filepath = save_transcript(
        agent_id=agent_id,
        session_id="sess_fail",
        turn_id="turn_err",
        user_message="测试",
        system_prompt="System",
        messages_history=[],
        tool_calls=[],
        final_response="",
        rounds=1,
        success=False,
        error="执行失败"
    )

    content = json.loads(filepath.read_text(encoding="utf-8"))
    assert content["success"] is False
    assert content["error"] == "执行失败"


def test_load_transcript(temp_db):
    """测试加载 transcript"""
    agent_id = "agent_test_load"
    session_id = "sess_456"
    turn_id = "turn_002"

    # 先保存
    save_transcript(
        agent_id=agent_id,
        session_id=session_id,
        turn_id=turn_id,
        user_message="加载测试",
        system_prompt="System",
        messages_history=[],
        tool_calls=[],
        final_response="回复",
        rounds=1,
        success=True
    )

    # 加载
    transcript = load_transcript(agent_id, session_id, turn_id)

    assert transcript is not None
    assert transcript["session_id"] == session_id
    assert transcript["turn_id"] == turn_id
    assert transcript["user_message"] == "加载测试"


def test_load_transcript_not_exists(temp_db):
    """测试加载不存在的 transcript"""
    transcript = load_transcript("agent_test", "sess_999", "turn_999")
    assert transcript is None


def test_list_transcripts_empty(temp_db):
    """测试列出空 transcripts"""
    agent_id = "agent_test_empty"
    transcripts = list_transcripts(agent_id)
    assert transcripts == []


def test_list_transcripts_all(temp_db):
    """测试列出所有 transcripts"""
    agent_id = "agent_test_list"

    # 创建多个 transcripts
    save_transcript(agent_id, "sess_1", "turn_1", "msg1", "sys", [], [], "resp1", 1, True)
    save_transcript(agent_id, "sess_1", "turn_2", "msg2", "sys", [], [], "resp2", 1, True)
    save_transcript(agent_id, "sess_2", "turn_1", "msg3", "sys", [], [], "resp3", 1, True)

    transcripts = list_transcripts(agent_id)

    assert len(transcripts) == 3
    assert "sess_1_turn_1" in transcripts
    assert "sess_1_turn_2" in transcripts
    assert "sess_2_turn_1" in transcripts


def test_list_transcripts_by_session(temp_db):
    """测试按 session 过滤 transcripts"""
    agent_id = "agent_test_filter"

    # 创建不同 session 的 transcripts
    save_transcript(agent_id, "sess_A", "turn_1", "msg1", "sys", [], [], "resp1", 1, True)
    save_transcript(agent_id, "sess_A", "turn_2", "msg2", "sys", [], [], "resp2", 1, True)
    save_transcript(agent_id, "sess_B", "turn_1", "msg3", "sys", [], [], "resp3", 1, True)

    # 只列出 sess_A 的
    transcripts = list_transcripts(agent_id, session_id="sess_A")

    assert len(transcripts) == 2
    assert "sess_A_turn_1" in transcripts
    assert "sess_A_turn_2" in transcripts
    assert "sess_B_turn_1" not in transcripts


def test_transcript_preserves_unicode(temp_db):
    """测试 transcript 正确保存中文等 Unicode 字符"""
    agent_id = "agent_test_unicode"

    filepath = save_transcript(
        agent_id=agent_id,
        session_id="sess_cn",
        turn_id="turn_cn",
        user_message="你好，世界！",
        system_prompt="系统提示",
        messages_history=[{"role": "user", "content": "测试中文"}],
        tool_calls=[],
        final_response="中文回复：成功",
        rounds=1,
        success=True
    )

    # 加载并验证
    transcript = load_transcript(agent_id, "sess_cn", "turn_cn")
    assert transcript["user_message"] == "你好，世界！"
    assert transcript["system_prompt"] == "系统提示"
    assert transcript["final_response"] == "中文回复：成功"
