"""游戏行业来源的热点采集节点。"""

from __future__ import annotations

from game_wechat_agent.config.settings import load_settings
from game_wechat_agent.integrations.search.base import (
    DEFAULT_GAME_HOTSPOT_QUERIES,
    SearchHotspotCollector,
)
from game_wechat_agent.integrations.search.bocha import BochaSearchClient
from game_wechat_agent.workflows.game_article.state import GameArticleState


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
    collector = SearchHotspotCollector(BochaSearchClient(settings.bocha_settings))
    hotspots = collector.collect(list(DEFAULT_GAME_HOTSPOT_QUERIES))
    if not hotspots:
        raise ValueError("博查搜索未返回可用热点结果。")
    return {"raw_hotspots": hotspots}
