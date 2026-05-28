import json
from pathlib import Path

from game_wechat_agent.workflows.game_article.graph import compiled_graph


def test_langgraph_json_points_to_compiled_graph() -> None:
    config = json.loads(Path("langgraph.json").read_text(encoding="utf-8"))

    assert tuple(config["graphs"]) == ("game_article",)
    assert config["graphs"]["game_article"].endswith("graph.py:compiled_graph")
    assert config["env"] == ".env.langgraph"
    assert compiled_graph is not None

