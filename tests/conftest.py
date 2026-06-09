from pathlib import Path

import pytest

from team_agent.config import AppConfig


@pytest.fixture
def test_config(tmp_path: Path) -> AppConfig:
    return AppConfig(
        data_dir=tmp_path / "data",
        provider_base_url="http://test-provider/v1",
        provider_api_key="test-key",
        provider_model="test-model",
        provider_replay_reasoning_content=True,
        provider_send_parallel_tool_calls=False,
        bash_network_allowed=True,
    )
