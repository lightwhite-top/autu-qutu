"""通用搜索采集接口定义。"""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import TYPE_CHECKING, Protocol
from urllib.parse import urlparse

from pydantic import BaseModel, Field, HttpUrl

if TYPE_CHECKING:
    from game_wechat_agent.workflows.game_article.state import HotspotRecord


class QualityAction(StrEnum):
    """搜索质量检查对单条结果采取的处理动作。"""

    KEEP = "keep"
    DOWNGRADE = "downgrade"
    FILTER = "filter"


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


class SearchQualityConfig(BaseModel):
    """搜索结果质量控制配置。

    `unsupported_sources` 同时匹配来源名和 URL 域名，适合屏蔽聚合站、资源站等
    已知不适合作为公众号选题证据的来源。
    """

    min_confidence: float = Field(default=0.55, ge=0.0, le=1.0)
    unsupported_sources: set[str] = Field(
        default_factory=lambda: {
            "download",
            "apk",
            "破解版",
            "私服",
            "站长之家",
            "csdn",
            "github",
            "pypi",
        }
    )
    spam_title_keywords: set[str] = Field(
        default_factory=lambda: {
            "破解版",
            "无限金币",
            "无限钻石",
            "变态版",
            "私服",
            "辅助",
            "外挂",
            "福利码",
            "礼包码",
            "下载",
            "安装包",
        }
    )
    downgrade_summary_keywords: set[str] = Field(
        default_factory=lambda: {
            "点击查看",
            "阅读全文",
            "暂无摘要",
            "相关搜索",
        }
    )


class SearchQualityDecision(BaseModel):
    """单条搜索结果的质量检查结论。"""

    action: QualityAction
    reasons: list[str] = Field(default_factory=list)
    confidence: float = Field(default=0.75, ge=0.0, le=1.0)


class SearchQualityAudit(BaseModel):
    """被过滤或降级的搜索结果审计记录。"""

    title: str
    source: str
    url: HttpUrl | None = None
    action: QualityAction
    reasons: list[str] = Field(default_factory=list)
    confidence: float = Field(ge=0.0, le=1.0)


class SearchClient(Protocol):
    """搜索服务客户端需要实现的协议。"""

    def search(self, query: SearchQuery) -> list[SearchResult]:
        """执行真实搜索并返回结构化结果。"""


def search_results_to_hotspots(
    results: list[SearchResult],
    *,
    quality_config: SearchQualityConfig | None = None,
) -> list[HotspotRecord]:
    """把真实搜索结果转换成工作流标准热点记录。

    该函数只返回可进入后续选题评分的记录；需要查看被过滤结果时，使用
    `SearchHotspotCollector.filtered_results`。
    """

    from game_wechat_agent.workflows.game_article.state import HotspotRecord

    observed_at = datetime.now(UTC).isoformat()
    hotspots: list[HotspotRecord] = []
    for result in results:
        decision = evaluate_search_result_quality(result, quality_config or SearchQualityConfig())
        if decision.action is QualityAction.FILTER:
            continue

        tags = list(result.tags)
        if decision.action is QualityAction.DOWNGRADE:
            tags.extend(f"quality:downgraded:{reason}" for reason in decision.reasons)

        hotspots.append(
            HotspotRecord(
                source=result.source,
                title=result.title,
                summary=result.snippet,
                url=result.url,
                observed_at=observed_at,
                popularity_signal=result.popularity_signal,
                extraction_confidence=decision.confidence,
                tags=sorted(set(tags)),
            )
        )
    return hotspots


def evaluate_search_result_quality(
    result: SearchResult,
    config: SearchQualityConfig | None = None,
) -> SearchQualityDecision:
    """基于可解释规则评估搜索结果质量。"""

    active_config = config or SearchQualityConfig()
    title = result.title.strip()
    snippet = result.snippet.strip()
    reasons: list[str] = []

    if not title:
        reasons.append("empty_title")
    if not snippet:
        reasons.append("empty_summary")
    if _matches_spam_title(title, active_config.spam_title_keywords):
        reasons.append("spam_title")
    if _matches_unsupported_source(result, active_config.unsupported_sources):
        reasons.append("unsupported_source")

    if any(reason in reasons for reason in ["empty_title", "empty_summary", "spam_title"]):
        return SearchQualityDecision(action=QualityAction.FILTER, reasons=reasons, confidence=0.0)

    confidence = _estimate_result_confidence(result, active_config)
    if confidence < active_config.min_confidence:
        reasons.append("low_confidence")

    if "unsupported_source" in reasons:
        return SearchQualityDecision(
            action=QualityAction.FILTER,
            reasons=reasons,
            confidence=confidence,
        )
    if reasons:
        return SearchQualityDecision(
            action=QualityAction.DOWNGRADE,
            reasons=reasons,
            confidence=confidence,
        )
    return SearchQualityDecision(action=QualityAction.KEEP, confidence=confidence)


class SearchHotspotCollector:
    """基于真实搜索客户端的游戏热点采集器。"""

    def __init__(
        self,
        client: SearchClient,
        quality_config: SearchQualityConfig | None = None,
    ) -> None:
        self._client = client
        self._quality_config = quality_config or SearchQualityConfig()
        self.filtered_results: list[SearchQualityAudit] = []
        self.downgraded_results: list[SearchQualityAudit] = []

    def collect(self, queries: list[SearchQuery]) -> list[HotspotRecord]:
        """执行多组真实查询并返回通过质量控制的标准化热点。"""

        results: list[SearchResult] = []
        self.filtered_results = []
        self.downgraded_results = []
        for query in queries:
            query_results = self._client.search(query)
            for result in query_results:
                results.append(
                    result.model_copy(
                        update={"tags": sorted(set(result.tags).union(query.tags))}
                    )
                )
        for result in results:
            decision = evaluate_search_result_quality(result, self._quality_config)
            if decision.action is QualityAction.FILTER:
                self.filtered_results.append(_quality_audit(result, decision))
            elif decision.action is QualityAction.DOWNGRADE:
                self.downgraded_results.append(_quality_audit(result, decision))
        return search_results_to_hotspots(results, quality_config=self._quality_config)


def _quality_audit(result: SearchResult, decision: SearchQualityDecision) -> SearchQualityAudit:
    """把质量检查结论转换成可供调试读取的审计记录。"""

    return SearchQualityAudit(
        title=result.title,
        source=result.source,
        url=result.url,
        action=decision.action,
        reasons=decision.reasons,
        confidence=decision.confidence,
    )


def _matches_spam_title(title: str, spam_keywords: set[str]) -> bool:
    """识别明显不适合作为行业选题来源的标题党或资源下载标题。"""

    normalized = title.lower()
    return any(keyword.lower() in normalized for keyword in spam_keywords)


def _matches_unsupported_source(result: SearchResult, unsupported_sources: set[str]) -> bool:
    """同时检查来源名和 URL 域名是否命中不支持来源。"""

    candidates = [result.source.lower()]
    if result.url is not None:
        host = urlparse(str(result.url)).netloc.lower()
        candidates.append(host)
    return any(
        pattern.lower() in candidate
        for pattern in unsupported_sources
        for candidate in candidates
    )


def _estimate_result_confidence(result: SearchResult, config: SearchQualityConfig) -> float:
    """用稳定的字段完整度启发式估计结果可信度。"""

    confidence = 0.75
    if result.url is None:
        confidence -= 0.05
    if len(result.title.strip()) < 8:
        confidence -= 0.15
    if len(result.snippet.strip()) < 20:
        confidence -= 0.10
    if any(keyword in result.snippet for keyword in config.downgrade_summary_keywords):
        confidence -= 0.10
    return max(0.0, min(1.0, confidence))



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


def build_game_hotspot_queries(game_name: str) -> tuple[SearchQuery, ...]:
    """为单个游戏构造近期热点搜索词。

    这些查询面向“输入游戏名后生成文章”的简化流程，覆盖新闻、版本更新、
    玩家讨论和商业化/赛事等常见角度。返回结构化 `SearchQuery`，方便继续复用
    现有搜索质量过滤和热点转换链路。
    """

    normalized = game_name.strip()
    if not normalized:
        raise ValueError("游戏名不能为空")

    return (
        SearchQuery(
            query=f"{normalized} 最近 热点 新闻 更新",
            source="bocha-game-recent-news",
            tags=[normalized, "近期热点", "游戏新闻"],
        ),
        SearchQuery(
            query=f"{normalized} 版本更新 活动 赛季 公告",
            source="bocha-game-update-signal",
            tags=[normalized, "版本更新", "官方动态"],
        ),
        SearchQuery(
            query=f"{normalized} 玩家讨论 争议 评价 社区",
            source="bocha-game-community-signal",
            tags=[normalized, "玩家讨论", "社区舆论"],
        ),
        SearchQuery(
            query=f"{normalized} 商业化 电竞 赛事 联动 数据",
            source="bocha-game-industry-signal",
            tags=[normalized, "商业化", "行业观察"],
        ),
    )
