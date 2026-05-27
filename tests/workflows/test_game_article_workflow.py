import pytest

from game_wechat_agent.workflows.game_article.graph import build_graph
from game_wechat_agent.workflows.game_article.nodes import hotspot_collectors
from game_wechat_agent.workflows.game_article.state import HotspotRecord


class MissingBochaSettings:
    @property
    def bocha_settings(self) -> object:
        raise ValueError("缺少博查搜索配置：BOCHA_API_KEY")


def test_workflow_requires_real_hotspot_input(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(hotspot_collectors, "load_settings", lambda: MissingBochaSettings())
    workflow = build_graph().compile()

    with pytest.raises(ValueError, match="BOCHA_API_KEY"):
        workflow.invoke({})


def test_workflow_runs_with_provided_hotspots() -> None:
    workflow = build_graph().compile()
    result = workflow.invoke(
        {
            "raw_hotspots": [
                HotspotRecord(
                    source="game-media",
                    title="国产独立游戏进入 Steam 愿望单榜单",
                    summary="多个产品在海外平台获得曝光。",
                    observed_at="2026-05-27T00:00:00+00:00",
                    popularity_signal="wishlist growth",
                    extraction_confidence=0.8,
                    tags=["Steam", "独立游戏", "出海"],
                )
            ]
        }
    )

    assert result["final_review_status"] == "approved"
    assert result["final_package"].selected_topic == "国产独立游戏进入 Steam 愿望单榜单"
    assert result["final_package"].title_candidates
