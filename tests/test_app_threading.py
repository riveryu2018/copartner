import queue
import threading
import importlib.util
from pathlib import Path

from team_agent.services import AppServices
from team_agent.seed import initialize_demo


def load_app_module():
    """Load the Streamlit entrypoint module from the repository root."""
    spec = importlib.util.spec_from_file_location("team_agent_streamlit_app", Path("app.py"))
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_current_services_can_be_reused_across_streamlit_script_threads(monkeypatch, test_config):
    """Streamlit reruns can reuse cached resources from a different script thread."""
    app = load_app_module()
    initialize_demo(test_config)
    app.app_config.clear()
    monkeypatch.setattr(app, "load_config", lambda: test_config)

    first_thread_services = queue.Queue()
    second_thread_result = queue.Queue()
    ready = threading.Event()
    done = threading.Event()

    def create_services():
        service = app.current_services()
        service.list_sessions("alice")
        first_thread_services.put(service)
        ready.set()
        done.wait(timeout=5)

    def reuse_services():
        service = app.current_services()
        try:
            service.list_sessions("alice")
        except Exception as exc:  # pragma: no cover - assertion reports exact failure.
            second_thread_result.put(exc)
        else:
            second_thread_result.put(service)

    thread_a = threading.Thread(target=create_services)
    thread_a.start()
    assert ready.wait(timeout=5)

    thread_b = threading.Thread(target=reuse_services)
    thread_b.start()
    thread_b.join()
    done.set()
    thread_a.join()

    reused = second_thread_result.get()
    assert isinstance(reused, AppServices)
    assert reused is not first_thread_services.get()


def test_displayable_chat_events_include_provider_errors():
    app = load_app_module()
    events = [
        {"type": "checkpoint", "status": "approval_mode"},
        {"type": "message", "role": "user", "content": "你好"},
        {"type": "provider_error", "error": "provider unavailable"},
    ]

    visible = app.displayable_chat_events(events)

    assert [event["type"] for event in visible] == ["message", "provider_error"]
