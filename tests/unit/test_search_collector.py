from game_wechat_agent.integrations.search.base import (
    SearchQuery,
    SearchResult,
    search_results_to_hotspots,
)
from game_wechat_agent.integrations.search.bocha import parse_bocha_results


def test_search_results_to_hotspots_preserves_source_and_tags() -> None:
    results = [
        SearchResult(
            source="game-media",
            title="国产独立游戏进入 Steam 愿望单榜单",
            snippet="多个产品在海外平台获得曝光。",
            tags=["Steam", "独立游戏"],
        )
    ]

    hotspots = search_results_to_hotspots(results)

    assert len(hotspots) == 1
    assert hotspots[0].source == "game-media"
    assert hotspots[0].title == "国产独立游戏进入 Steam 愿望单榜单"
    assert hotspots[0].tags == ["Steam", "独立游戏"]


def test_parse_bocha_results_reads_web_pages() -> None:
    raw = {
        "webPages": {
            "value": [
                {
                    "name": "游戏行业观察",
                    "url": "https://example.com/game",
                    "siteName": "Example Game",
                    "snippet": "游戏行业热点摘要。",
                    "summary": "更完整的游戏行业热点摘要。",
                }
            ]
        }
    }
    query = SearchQuery(
        source="bocha-game-search",
        query="游戏行业 热点",
        tags=["游戏行业"],
    )

    results = parse_bocha_results(raw, query)

    assert len(results) == 1
    assert results[0].title == "游戏行业观察"
    assert results[0].source == "Example Game"
    assert results[0].snippet == "更完整的游戏行业热点摘要。"
    assert results[0].tags == ["游戏行业"]
