"""搜索集成接口。"""

from game_wechat_agent.integrations.search.base import (
    DEFAULT_GAME_HOTSPOT_QUERIES,
    QualityAction,
    SearchClient,
    SearchHotspotCollector,
    SearchQualityAudit,
    SearchQualityConfig,
    SearchQualityDecision,
    SearchQuery,
    SearchResult,
    evaluate_search_result_quality,
    search_results_to_hotspots,
)

__all__ = [
    "DEFAULT_GAME_HOTSPOT_QUERIES",
    "QualityAction",
    "SearchClient",
    "SearchHotspotCollector",
    "SearchQualityAudit",
    "SearchQualityConfig",
    "SearchQualityDecision",
    "SearchQuery",
    "SearchResult",
    "evaluate_search_result_quality",
    "search_results_to_hotspots",
]
