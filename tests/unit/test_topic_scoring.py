from game_wechat_agent.workflows.game_article.nodes.topic_filter import score_hotspot
from game_wechat_agent.workflows.game_article.state import HotspotRecord


def test_score_hotspot_exposes_weighted_total() -> None:
    record = HotspotRecord(
        source="game-media",
        title="国产独立游戏进入 Steam 愿望单榜单",
        summary="多个产品在海外平台获得曝光。",
        observed_at="2026-05-27T00:00:00+00:00",
        popularity_signal="wishlist growth",
        extraction_confidence=0.8,
        tags=["Steam", "独立游戏", "出海"],
    )

    score = score_hotspot(record)

    assert score.industry_value == 0.85
    assert score.risk_score == 0.15
    assert score.total > 0.7

