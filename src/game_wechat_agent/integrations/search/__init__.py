"""搜索集成接口。"""

from game_wechat_agent.integrations.search.base import (
    DEFAULT_GAME_HOTSPOT_QUERIES,
    SearchClient,
    SearchHotspotCollector,
    SearchQuery,
    SearchResult,
    search_results_to_hotspots,
)

__all__ = [
    "DEFAULT_GAME_HOTSPOT_QUERIES",
    "SearchClient",
    "SearchHotspotCollector",
    "SearchQuery",
    "SearchResult",
    "search_results_to_hotspots",
]

