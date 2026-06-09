"""Streamlit UI for the Team Agent MVP."""

from __future__ import annotations

import json

import streamlit as st

from team_agent.config import MEMBERS, load_config
from team_agent.db import connect_db, init_schema
from team_agent.services import AppServices


@st.cache_resource
def app_config():
    """Return process-wide configuration safe to share across rerun threads."""
    return load_config()


def current_services() -> AppServices:
    """Create a service facade bound to the current Streamlit script thread."""
    config = app_config()
    conn = connect_db(config)
    init_schema(conn)
    return AppServices(config, conn)


def login_page() -> None:
    """Render the fixed demo login page."""
    st.title("Team Agent MVP")
    with st.form("login_form"):
        username = st.selectbox("用户名", ["alice", "bob", "carol"], format_func=lambda key: MEMBERS[key].display_name)
        password = st.text_input("口令", type="password")
        submitted = st.form_submit_button("登录")
    if submitted:
        identity = current_services().login(username, password)
        if identity is None:
            st.error("用户名或口令错误")
            return
        st.session_state["identity"] = identity
        st.session_state["session_id"] = None
        st.session_state["approval_mode"] = "default"
        st.rerun()


def sidebar(identity) -> None:
    """Render session controls in the sidebar."""
    st.sidebar.caption("当前用户")
    st.sidebar.write(f"{identity.display_name} / {identity.member_id}")
    st.sidebar.caption("当前 Agent")
    st.sidebar.write(identity.agent_id)
    st.session_state["approval_mode"] = st.sidebar.radio(
        "approval mode",
        ["default", "trusted_workspace"],
        index=0 if st.session_state.get("approval_mode", "default") == "default" else 1,
    )
    if st.sidebar.button("new session", use_container_width=True):
        session = current_services().create_session(identity.member_id)
        st.session_state["session_id"] = session.id
        st.rerun()
    if st.sidebar.button("退出登录", use_container_width=True):
        st.session_state.clear()
        st.rerun()

    sessions = current_services().list_sessions(identity.member_id)
    if sessions:
        ids = [session.id for session in sessions]
        active = st.session_state.get("session_id") or ids[0]
        st.session_state["session_id"] = st.sidebar.selectbox(
            "session",
            ids,
            index=ids.index(active) if active in ids else 0,
        )


def ensure_session(identity) -> str:
    """Return the active chat session id, creating one lazily."""
    if not st.session_state.get("session_id"):
        session = current_services().create_session(identity.member_id)
        st.session_state["session_id"] = session.id
    return st.session_state["session_id"]


def displayable_chat_events(events: list[dict]) -> list[dict]:
    """Return transcript events that should be visible in the chat timeline."""
    return [event for event in events if event.get("type") in {"message", "provider_error"}]


def chat_tab(identity) -> None:
    """Render chat messages, tool timeline, confirmation card, and input."""
    session_id = ensure_session(identity)
    service = current_services()
    pending = service.pending_confirmation(session_id, identity.member_id)
    active_turn = service.active_turn(session_id, identity.member_id)

    for event in displayable_chat_events(service.transcript_events(session_id, identity.member_id)):
        if event.get("type") == "provider_error":
            st.error(f"模型请求失败：{event.get('error') or 'unknown provider error'}")
            continue
        role = event.get("role")
        if role in {"user", "assistant"}:
            with st.chat_message(role):
                st.write(event.get("content") or "")
                if event.get("reasoning_content"):
                    with st.expander("reasoning", expanded=False):
                        st.write(event["reasoning_content"])
                if event.get("tool_calls"):
                    with st.expander("tools", expanded=False):
                        for call in event["tool_calls"]:
                            fn = call.get("function") or {}
                            st.code(
                                json.dumps(
                                    {
                                        "id": call.get("id"),
                                        "name": fn.get("name"),
                                        "arguments": fn.get("arguments"),
                                    },
                                    ensure_ascii=False,
                                    indent=2,
                                ),
                                language="json",
                            )
        elif role == "tool":
            with st.expander(f"tool: {event.get('name')}", expanded=False):
                st.code(event.get("content") or "", language="json")

    if pending is not None:
        st.warning(f"等待确认：{pending['tool_name']}")
        with st.form(f"confirm_{pending['id']}"):
            edited = st.text_area("JSON 参数", value=pending["arguments"], height=160)
            confirm = st.form_submit_button("确认执行")
            cancel = st.form_submit_button("取消")
        if confirm:
            try:
                executed_arguments = json.loads(edited)
            except json.JSONDecodeError as exc:
                st.error(f"JSON 无效：{exc}")
            else:
                service.confirm_pending_tool(
                    session_id,
                    pending["turn_id"],
                    pending["tool_call_id"],
                    executed_arguments,
                    member_id=identity.member_id,
                )
                st.rerun()
        if cancel:
            service.cancel_pending_tool(
                session_id,
                pending["turn_id"],
                pending["tool_call_id"],
                member_id=identity.member_id,
            )
            st.rerun()

    running_turn_id = active_turn["id"] if active_turn and active_turn["status"] == "running" else None
    if running_turn_id is not None:
        st.info("Agent 正在执行。页面停止或网络中断后，可点击中断释放当前 turn。")

    interrupt_turn_id = pending["turn_id"] if pending is not None else running_turn_id
    cols = st.columns([1, 4])
    if cols[0].button("中断", disabled=interrupt_turn_id is None):
        service.interrupt_turn(session_id, interrupt_turn_id, member_id=identity.member_id)
        st.rerun()

    input_disabled = pending is not None or running_turn_id is not None
    prompt = st.chat_input("发送消息", disabled=input_disabled)
    if prompt:
        with st.chat_message("user"):
            st.write(prompt)
        with st.chat_message("assistant"):
            assistant_placeholder = st.empty()
            reasoning_placeholder = st.empty()
            assistant_text = ""
            reasoning_text = ""
            with st.status("Agent 正在思考...", expanded=False):
                for event in service.send_user_message_stream(
                    session_id,
                    identity.member_id,
                    prompt,
                    st.session_state.get("approval_mode", "default"),
                ):
                    if event["type"] == "assistant_delta":
                        assistant_text += event.get("content") or ""
                        assistant_placeholder.write(assistant_text)
                    elif event["type"] == "reasoning_delta":
                        reasoning_text += event.get("content") or ""
                        reasoning_placeholder.caption(reasoning_text)
                    elif event["type"] == "error":
                        assistant_placeholder.error("模型请求失败，请查看对话记录中的错误详情。")
        st.rerun()


def my_memory_tab(identity) -> None:
    """Render private memory management controls."""
    service = current_services()
    for memory in service.list_private_memories(identity.member_id):
        with st.container(border=True):
            st.caption(f"{memory['id']} · v{memory['version']} · {memory['updated_at']}")
            content = st.text_area("内容", memory["content"], key=f"private_content_{memory['id']}")
            cols = st.columns(3)
            if cols[0].button("保存", key=f"private_save_{memory['id']}"):
                service.update_memory_from_ui(memory["id"], content, identity.member_id)
                st.rerun()
            if cols[1].button("删除", key=f"private_delete_{memory['id']}"):
                service.delete_memory_from_ui(memory["id"], identity.member_id)
                st.rerun()
            if cols[2].button("共享到团队空间", key=f"private_share_{memory['id']}"):
                service.share_memory_to_team(memory["id"], identity.member_id)
                st.rerun()


def team_space_tab(identity) -> None:
    """Render shared team memory management controls."""
    service = current_services()
    for memory in service.list_team_memories():
        with st.container(border=True):
            st.caption(
                f"{memory['id']} · 来源 {memory['created_by_member_id']} · v{memory['version']} · {memory['updated_at']}",
            )
            content = st.text_area("内容", memory["content"], key=f"team_content_{memory['id']}")
            cols = st.columns(2)
            if cols[0].button("保存", key=f"team_save_{memory['id']}"):
                service.update_memory_from_ui(memory["id"], content, identity.member_id, team_id="demo_team")
                st.rerun()
            if cols[1].button("删除", key=f"team_delete_{memory['id']}"):
                service.delete_memory_from_ui(memory["id"], identity.member_id, team_id="demo_team")
                st.rerun()


def inbox_tab(identity) -> None:
    """Render agent inbox messages for the logged-in member."""
    service = current_services()
    session_id = ensure_session(identity)
    for message in service.list_inbox(identity.member_id):
        with st.container(border=True):
            st.caption(f"{message['from_agent_id']} -> {message['to_agent_id']} · {message['status']}")
            st.write(message["content"])
            disabled = message["status"] == "handled"
            if st.button("用当前 Agent 处理", key=f"handle_{message['id']}", disabled=disabled):
                service.handle_inbox_message(identity.member_id, message["id"], session_id)
                st.rerun()


def team_summary_tab(identity) -> None:
    """Render team summary runner and transcript output."""
    service = current_services()
    if st.button("运行团队总结 Agent"):
        service.run_team_summary(identity.member_id)
        st.rerun()
    rows = service.conn.execute(
        "select id from sessions where agent_id = 'team_summary_agent' order by created_at asc limit 1",
    ).fetchall()
    if rows:
        for event in service.transcript_events(rows[0]["id"]):
            if event.get("role") == "assistant" and event.get("content"):
                with st.chat_message("assistant"):
                    st.write(event["content"])


def main() -> None:
    """Run the Streamlit application."""
    st.set_page_config(page_title="Team Agent MVP", layout="wide")
    identity = st.session_state.get("identity")
    if identity is None:
        login_page()
        return
    sidebar(identity)
    tabs = st.tabs(["Chat", "My Memory", "Team Space", "Inbox", "Team Summary"])
    with tabs[0]:
        chat_tab(identity)
    with tabs[1]:
        my_memory_tab(identity)
    with tabs[2]:
        team_space_tab(identity)
    with tabs[3]:
        inbox_tab(identity)
    with tabs[4]:
        team_summary_tab(identity)


if __name__ == "__main__":
    main()
