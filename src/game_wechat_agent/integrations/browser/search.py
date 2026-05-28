"""兼容旧 browser.search 导入路径的搜索接口导出。"""

from game_wechat_agent.integrations.search.base import (
    DEFAULT_GAME_HOTSPOT_QUERIES,
    SearchQuery,
    SearchResult,
    build_game_hotspot_queries,
    search_results_to_hotspots,
)
from game_wechat_agent.integrations.search.base import (
    SearchClient as BrowserSearchClient,
)
from game_wechat_agent.integrations.search.base import (
    SearchHotspotCollector as BrowserSearchHotspotCollector,
)

__all__ = [
    "DEFAULT_GAME_HOTSPOT_QUERIES",
    "BrowserSearchClient",
    "BrowserSearchHotspotCollector",
    "SearchQuery",
    "SearchResult",
    "build_game_hotspot_queries",
    "search_results_to_hotspots",
]

