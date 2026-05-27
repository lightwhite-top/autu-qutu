"""分析路由和大纲规划节点。"""

from __future__ import annotations

from typing import Literal

from game_wechat_agent.agents.registry import build_default_registry
from game_wechat_agent.workflows.game_article.state import GameArticleState

DEEP_TOPIC_TAGS = {"出海", "商业化", "Steam", "公司", "品类", "独立游戏"}


def route_analysis_depth(state: GameArticleState) -> GameArticleState:
    """根据选题标签和行业复杂度选择快速或深度分析。"""

    selected = state["selected_topic"]
    depth: Literal["quick", "deep"] = (
        "deep" if DEEP_TOPIC_TAGS.intersection(selected.tags) else "quick"
    )
    return {"analysis_depth": depth}


def build_analysis_brief(state: GameArticleState) -> GameArticleState:
    """结合专属分析 Agent prompt 构造简要分析材料。"""

    registry = build_default_registry()
    analyst_prompt = registry.get("game_industry_analyst").load_prompt()
    topic = state["selected_topic"]
    note = state["research_note"]
    prompt_marker = analyst_prompt.splitlines()[0] if analyst_prompt else "GameIndustryAnalyst"
    brief = (
        f"{prompt_marker}\n"
        f"选题：{topic.title}\n"
        f"分析深度：{state.get('analysis_depth', 'quick')}\n"
        f"关键事实：{'；'.join(note.key_facts)}"
    )
    return {"analysis_brief": brief}


def plan_article_outline(state: GameArticleState) -> GameArticleState:
    """根据研究和分析结果规划公众号文章大纲。"""

    topic = state["selected_topic"]
    return {
        "outline": [
            f"开场：为什么 {topic.title} 值得游戏行业关注",
            "事实层：热点发生了什么，已有信息来自哪里",
            "结构层：它反映了产品、用户或商业化上的什么变化",
            "判断层：对游戏公司、开发者和玩家意味着什么",
            "结尾：保留不确定性和后续观察点",
        ]
    }
