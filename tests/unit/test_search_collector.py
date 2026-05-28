from game_wechat_agent.integrations.search.base import (
    QualityAction,
    SearchHotspotCollector,
    SearchQualityConfig,
    SearchQuery,
    SearchResult,
    build_game_hotspot_queries,
    evaluate_search_result_quality,
    search_results_to_hotspots,
)
from game_wechat_agent.integrations.search.bocha import parse_bocha_results
from game_wechat_agent.workflows.game_article.nodes.hotspot_collectors import (
    _queries_for_state,
    collect_game_hotspots,
    plan_game_hotspot_queries,
)
from game_wechat_agent.workflows.game_article.state import HotspotRecord, PlannedSearchQuery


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


def test_quality_filter_removes_empty_and_spam_results() -> None:
    results = [
        SearchResult(
            source="Example Game",
            title="",
            snippet="有摘要但缺少标题",
            tags=["游戏行业"],
        ),
        SearchResult(
            source="download-site",
            title="热门手游破解版无限金币下载",
            snippet="资源下载页，不适合作为行业选题证据。",
            tags=["手游"],
        ),
        SearchResult(
            source="GameLook",
            title="游戏公司新品测试带动社区讨论",
            snippet="多个渠道的玩家讨论和媒体报道共同指向新品测试热度。",
            tags=["公司动态"],
        ),
    ]

    hotspots = search_results_to_hotspots(results)

    assert len(hotspots) == 1
    assert hotspots[0].title == "游戏公司新品测试带动社区讨论"


def test_quality_downgrade_records_reason_and_confidence() -> None:
    result = SearchResult(
        source="GameLook",
        title="新品测试",
        snippet="点击查看",
        tags=["公司动态"],
    )

    decision = evaluate_search_result_quality(
        result,
        SearchQualityConfig(min_confidence=0.7),
    )
    hotspots = search_results_to_hotspots(
        [result],
        quality_config=SearchQualityConfig(min_confidence=0.7),
    )

    assert decision.action is QualityAction.DOWNGRADE
    assert "low_confidence" in decision.reasons
    assert len(hotspots) == 1
    assert hotspots[0].extraction_confidence < 0.7
    assert "quality:downgraded:low_confidence" in hotspots[0].tags


def test_collector_records_filter_and_downgrade_reasons() -> None:
    class FakeSearchClient:
        def search(self, query: SearchQuery) -> list[SearchResult]:
            return [
                SearchResult(source="GameLook", title="", snippet="缺少标题", tags=[]),
                SearchResult(source="GameLook", title="短题", snippet="点击查看", tags=[]),
                SearchResult(
                    source="GameLook",
                    title="国产独立游戏进入 Steam 愿望单榜单",
                    snippet="多个产品在海外平台获得曝光，具备进一步跟踪价值。",
                    tags=[],
                ),
            ]

    collector = SearchHotspotCollector(
        FakeSearchClient(),
        quality_config=SearchQualityConfig(min_confidence=0.7),
    )

    hotspots = collector.collect(
        [SearchQuery(source="bocha-game-search", query="游戏行业 热点", tags=["游戏行业"])]
    )

    assert len(hotspots) == 2
    assert collector.filtered_results[0].action is QualityAction.FILTER
    assert "empty_title" in collector.filtered_results[0].reasons
    assert collector.downgraded_results[0].action is QualityAction.DOWNGRADE
    assert "low_confidence" in collector.downgraded_results[0].reasons


def test_parse_bocha_keeps_empty_fields_for_quality_filter() -> None:
    raw = {
        "webPages": {
            "value": [
                {
                    "name": "",
                    "url": "https://example.com/empty",
                    "siteName": "Example Game",
                    "snippet": "",
                }
            ]
        }
    }
    query = SearchQuery(source="bocha-game-search", query="游戏行业 热点", tags=["游戏行业"])

    results = parse_bocha_results(raw, query)
    decision = evaluate_search_result_quality(results[0])

    assert len(results) == 1
    assert decision.action is QualityAction.FILTER
    assert decision.reasons == ["empty_title", "empty_summary"]


def test_collect_game_hotspots_uses_caller_raw_hotspots_without_bocha(monkeypatch) -> None:
    raw_hotspot = HotspotRecord(
        source="manual",
        title="人工输入热点",
        summary="调用方提供的记录仍交给后续节点做标准化和评分。",
        observed_at="2026-05-27T00:00:00+00:00",
        extraction_confidence=0.4,
        tags=["人工输入"],
    )

    def fail_load_settings() -> None:
        raise AssertionError("不应在已有 raw_hotspots 时读取 Bocha 配置")

    monkeypatch.setattr(
        "game_wechat_agent.workflows.game_article.nodes.hotspot_collectors.load_settings",
        fail_load_settings,
    )

    state = collect_game_hotspots({"raw_hotspots": [raw_hotspot]})

    assert state == {"raw_hotspots": [raw_hotspot]}


def test_build_game_hotspot_queries_uses_game_name() -> None:
    queries = build_game_hotspot_queries("三角洲行动")

    assert len(queries) == 4
    assert all("三角洲行动" in query.query for query in queries)
    assert queries[0].tags == ["三角洲行动", "近期热点", "游戏新闻"]


def test_queries_for_state_prefers_planned_queries() -> None:
    planned = [
        PlannedSearchQuery(
            query="三角洲行动 玩家讨论",
            source="llm-community",
            tags=["三角洲行动", "玩家讨论"],
        )
    ]

    queries = _queries_for_state({"game_name": "三角洲行动", "planned_search_queries": planned})

    assert len(queries) == 1
    assert queries[0].query == "三角洲行动 玩家讨论"
    assert queries[0].source == "llm-community"


def test_plan_game_hotspot_queries_skips_when_raw_hotspots_exist() -> None:
    raw_hotspot = HotspotRecord(
        source="manual",
        title="人工输入热点",
        summary="已有热点时无需规划搜索词。",
        observed_at="2026-05-27T00:00:00+00:00",
    )

    assert plan_game_hotspot_queries({"raw_hotspots": [raw_hotspot]}) == {}
