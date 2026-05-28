from game_wechat_agent.agents.registry import build_default_registry


def test_default_registry_loads_project_owned_prompts() -> None:
    registry = build_default_registry()

    assert registry.names() == (
        "ai_game_signal_researcher",
        "game_industry_analyst",
        "risk_reviewer",
        "search_query_planner",
        "topic_selector",
        "visual_director",
        "wechat_longform_writer",
    )
    for name in registry.names():
        definition = registry.get(name)
        assert definition.prompt_path.exists()
        assert "src" in definition.prompt_path.parts
        assert "prompts" in definition.prompt_path.parts
        prompt = definition.load_prompt()
        assert "边界" in prompt or "约束" in prompt
