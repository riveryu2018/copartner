from team_agent.config import get_agent_for_member, get_member


def test_fixed_member_agent_binding():
    assert get_member("alice").display_name == "Alice"
    assert get_agent_for_member("alice").agent_id == "alice_agent"
    assert get_agent_for_member("bob").agent_id == "bob_agent"
    assert get_agent_for_member("carol").agent_id == "carol_agent"


def test_config_fixture_uses_temp_data_dir(test_config):
    assert test_config.data_dir.name == "data"
    assert test_config.provider_replay_reasoning_content is True
    assert test_config.provider_send_parallel_tool_calls is False
