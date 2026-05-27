"""通用搜索采集接口定义。"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Protocol

from pydantic import BaseModel, Field, HttpUrl

if TYPE_CHECKING:
    from game_wechat_agent.workflows.game_article.state import HotspotRecord


class SearchQuery(BaseModel):
    """一次真实搜索调用的查询配置。"""

    query: str
    source: str
    tags: list[str] = Field(default_factory=list)


class SearchResult(BaseModel):
    """真实搜索服务返回的单条结构化结果。"""

    title: str
    url: HttpUrl | None = None
    snippet: str
    source: str
    popularity_signal: str | None = None
    tags: list[str] = Field(default_factory=list)


class SearchClient(Protocol):
    """搜索服务客户端需要实现的协议。"""

    def search(self, query: SearchQuery) -> list[SearchResult]:
        """执行真实搜索并返回结构化结果。"""


def search_results_to_hotspots(results: list[SearchResult]) -> list[HotspotRecord]:
    """把真实搜索结果转换成工作流标准热点记录。"""

    from game_wechat_agent.workflows.game_article.state import HotspotRecord

    observed_at = datetime.now(UTC).isoformat()
    hotspots: list[HotspotRecord] = []
    for result in results:
        hotspots.append(
            HotspotRecord(
                source=result.source,
                title=result.title,
                summary=result.snippet,
                url=result.url,
                observed_at=observed_at,
                popularity_signal=result.popularity_signal,
                extraction_confidence=0.75,
                tags=result.tags,
            )
        )
    return hotspots


class SearchHotspotCollector:
    """基于真实搜索客户端的游戏热点采集器。"""

    def __init__(self, client: SearchClient) -> None:
        self._client = client

    def collect(self, queries: list[SearchQuery]) -> list[HotspotRecord]:
        """执行多组真实查询并返回标准化热点。"""

        results: list[SearchResult] = []
        for query in queries:
            query_results = self._client.search(query)
            for result in query_results:
                results.append(
                    result.model_copy(
                        update={"tags": sorted(set(result.tags).union(query.tags))}
                    )
                )
        return search_results_to_hotspots(results)


DEFAULT_GAME_HOTSPOT_QUERIES: tuple[SearchQuery, ...] = (
    SearchQuery(query="游戏行业 热点", source="bocha-game-search", tags=["游戏行业"]),
    SearchQuery(
        query="游戏葡萄 GameLook 竞核 手游那点事",
        source="bocha-game-media",
        tags=["游戏媒体"],
    ),
    SearchQuery(
        query="TapTap 热门游戏 玩家讨论",
        source="bocha-player-community",
        tags=["玩家社区"],
    ),
    SearchQuery(
        query="Steam 国产独立游戏",
        source="bocha-market-signal",
        tags=["Steam", "独立游戏"],
    ),
    SearchQuery(
        query="二游 版本更新 玩家舆论",
        source="bocha-player-sentiment",
        tags=["二游", "玩家舆论"],
    ),
    SearchQuery(
        query="游戏公司 财报 新品 商业化",
        source="bocha-company-signal",
        tags=["公司动态", "商业化"],
    ),
)
