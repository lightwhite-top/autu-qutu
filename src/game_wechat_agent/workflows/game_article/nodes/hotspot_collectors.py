"""游戏行业来源的热点采集节点。"""

from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor, as_completed

import httpx
from pydantic import BaseModel, Field

from game_wechat_agent.agents.registry import build_default_registry
from game_wechat_agent.config.settings import load_settings
from game_wechat_agent.integrations.search.base import (
    DEFAULT_GAME_HOTSPOT_QUERIES,
    SearchClient,
    SearchQuery,
    SearchResult,
    evaluate_search_result_quality,
    search_results_to_hotspots,
)
from game_wechat_agent.integrations.search.bocha import BochaSearchClient
from game_wechat_agent.workflows.common.llm import invoke_agent_json
from game_wechat_agent.workflows.game_article.state import (
    GameArticleState,
    HotspotRecord,
    PlannedSearchQuery,
)

logger = logging.getLogger(__name__)


def collect_game_hotspots(state: GameArticleState) -> GameArticleState:
    """采集真实热点记录。

    调用方可以直接传入 `raw_hotspots`。如果没有传入，则使用博查 AI Search
    执行默认游戏行业查询；缺少博查配置时会明确失败，不生成模拟数据。博查派生结果
    会在搜索集成层进行质量过滤和降级，调用方传入的记录则保留给后续标准化与评分校验。
    """

    configured = state.get("raw_hotspots")
    if configured:
        return {"raw_hotspots": configured}

    settings = load_settings()
    queries = _queries_for_state(state)
    client = BochaSearchClient(settings.bocha_settings)
    logger.info("开始搜索热点：query_count=%s", len(queries))
    hotspots = _collect_queries_in_parallel(client, queries)
    if not hotspots:
        raise ValueError("博查搜索未返回可用热点结果。")
    logger.info("热点搜索完成：hotspot_count=%s", len(hotspots))
    return {
        "raw_hotspots": hotspots,
        "hotspot_queries": [query.query for query in queries],
    }


def plan_game_hotspot_queries(state: GameArticleState) -> GameArticleState:
    """用轻量模型根据游戏名规划搜索关键词列表。"""

    if state.get("raw_hotspots"):
        return {}

    if "planned_search_queries" in state:
        planned = state["planned_search_queries"]
        return {
            "planned_search_queries": planned,
            "hotspot_queries": [item.query for item in planned],
        }

    game_name = state.get("game_name", "").strip()
    if not game_name:
        fallback = [
            PlannedSearchQuery(query=item.query, source=item.source, tags=item.tags)
            for item in DEFAULT_GAME_HOTSPOT_QUERIES
        ]
        return {
            "planned_search_queries": fallback,
            "hotspot_queries": [item.query for item in fallback],
        }

    agent = build_default_registry().get("search_query_planner")
    logger.info("开始规划搜索词：game_name=%s", game_name)
    account_profile = state.get("account_profile")
    output, metadata = invoke_agent_json(
        node_name="plan_game_hotspot_queries",
        agent=agent,
        user_payload={
            "game_name": game_name,
            "account_profile": account_profile.model_dump(mode="json")
            if account_profile
            else None,
            "search_goal": "搜索该游戏最近可写成公众号文章的热点、更新、讨论和行业信号。",
            "max_queries": 6,
        },
        output_model=_SearchQueryPlanOutput,
    )
    planned = _sanitize_planned_queries(game_name, output.queries)
    logger.info("搜索词规划完成：queries=%s", [item.query for item in planned])
    return {
        "planned_search_queries": planned,
        "hotspot_queries": [item.query for item in planned],
        "node_metadata": [*state.get("node_metadata", []), metadata],
    }


def _queries_for_state(state: GameArticleState) -> list[SearchQuery]:
    """根据入口状态选择默认行业搜索或单游戏热点搜索。"""

    planned = state.get("planned_search_queries", [])
    if planned:
        return [
            SearchQuery(query=item.query, source=item.source, tags=item.tags)
            for item in planned
        ]
    return list(DEFAULT_GAME_HOTSPOT_QUERIES)


def _collect_queries_in_parallel(
    client: SearchClient,
    queries: list[SearchQuery],
) -> list[HotspotRecord]:
    """并行执行搜索并复用现有质量过滤逻辑转换为热点。"""

    results: list[SearchResult] = []
    # 博查接口对瞬时并发较敏感；这里保守限制为 1 路，避免触发 429 限流。
    with ThreadPoolExecutor(max_workers=1) as executor:
        future_to_query = {executor.submit(client.search, query): query for query in queries}
        for future in as_completed(future_to_query):
            query = future_to_query[future]
            try:
                logger.info("搜索关键词开始：query=%s", query.query)
                query_results = future.result()
            except (httpx.HTTPStatusError, httpx.RequestError):
                logger.exception("搜索关键词失败：query=%s", query.query)
                continue
            logger.info(
                "搜索关键词完成：query=%s result_count=%s",
                query.query,
                len(query_results),
            )
            for result in query_results:
                results.append(
                    result.model_copy(
                        update={"tags": sorted(set(result.tags).union(query.tags))}
                    )
                )

    # 显式跑一遍质量评估，方便后续需要扩展审计；转换函数会执行实际过滤。
    for result in results:
        evaluate_search_result_quality(result)
    return search_results_to_hotspots(results)


def _sanitize_planned_queries(
    game_name: str,
    queries: list[PlannedSearchQuery],
) -> list[PlannedSearchQuery]:
    """清洗模型输出，确保每条搜索词都围绕输入游戏。"""

    sanitized: list[PlannedSearchQuery] = []
    seen: set[str] = set()
    for item in queries:
        query = item.query.strip()
        if not query:
            continue
        if game_name not in query:
            query = f"{game_name} {query}"
        if query in seen:
            continue
        seen.add(query)
        tags = sorted(set([game_name, *item.tags]))
        sanitized.append(
            PlannedSearchQuery(
                query=query,
                source=item.source.strip() or "llm-game-search",
                tags=tags,
            )
        )
    if sanitized:
        return sanitized[:6]
    return [
        PlannedSearchQuery(
            query=f"{game_name} 最近 热点 新闻 更新",
            source="fallback-game-recent-news",
            tags=[game_name, "近期热点"],
        )
    ]


class _SearchQueryPlanOutput(BaseModel):
    """搜索词规划 Agent 的结构化输出。"""

    queries: list[PlannedSearchQuery] = Field(min_length=1)
