"""分析路由和大纲规划节点。"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from game_wechat_agent.agents.registry import build_default_registry
from game_wechat_agent.workflows.common.llm import invoke_agent_json
from game_wechat_agent.workflows.game_article.state import AIGameBrief, GameArticleState

DEEP_TOPIC_TAGS = {"出海", "商业化", "Steam", "公司", "品类", "独立游戏"}
AI_GAME_KEYWORDS = {"AI", "AIGC", "NPC", "智能体", "生成式", "大模型", "机器学习"}


def route_analysis_depth(state: GameArticleState) -> GameArticleState:
    """根据选题标签和行业复杂度选择快速或深度分析。"""

    selected = state["selected_topic"]
    depth: Literal["quick", "deep"] = (
        "deep" if DEEP_TOPIC_TAGS.intersection(selected.tags) else "quick"
    )
    return {"analysis_depth": depth}


def should_enrich_ai_game(state: GameArticleState) -> str:
    """判断是否需要进入 AI 与游戏交叉信号补充节点。"""

    selected = state["selected_topic"]
    note = state.get("research_note")
    haystacks = [
        selected.title,
        selected.summary,
        " ".join(selected.tags),
    ]
    if note:
        haystacks.extend(note.key_facts)
    joined = " ".join(haystacks)
    if any(keyword in joined for keyword in AI_GAME_KEYWORDS):
        return "enrich_ai_game_signal"
    return "plan_article_outline"


def build_analysis_brief(state: GameArticleState) -> GameArticleState:
    """结合专属分析 Agent prompt 生成行业分析材料。"""

    if "analysis_input" in state:
        return {"analysis_brief": state["analysis_input"]}

    registry = build_default_registry()
    agent = registry.get("game_industry_analyst")
    topic = state["selected_topic"]
    note = state["research_note"]

    if state.get("analysis_depth") == "deep":
        result, metadata = invoke_agent_json(
            node_name="build_analysis_brief",
            agent=agent,
            user_payload={
                "topic": topic.model_dump(mode="json"),
                "research_note": note.model_dump(mode="json"),
                "analysis_depth": state.get("analysis_depth", "quick"),
            },
            output_model=_AnalysisBriefOutput,
        )
        return {
            "analysis_brief": result.brief,
            "node_metadata": [*state.get("node_metadata", []), metadata],
        }

    brief = (
        f"选题：{topic.title}\n"
        f"分析深度：quick\n"
        f"关键事实：{'；'.join(note.key_facts)}\n"
        "快速判断：该选题适合先从事实、行业含义和不确定性三层展开。"
    )
    return {"analysis_brief": brief}


def enrich_ai_game_signal(state: GameArticleState) -> GameArticleState:
    """在 AI/game 相关选题上补充技术、产品和风险信号。"""

    if "ai_game_input" in state:
        return {"ai_game_brief": state["ai_game_input"]}

    agent = build_default_registry().get("ai_game_signal_researcher")
    result, metadata = invoke_agent_json(
        node_name="enrich_ai_game_signal",
        agent=agent,
        user_payload={
            "topic": state["selected_topic"].model_dump(mode="json"),
            "research_note": state["research_note"].model_dump(mode="json"),
            "analysis_brief": state["analysis_brief"],
        },
        output_model=AIGameBrief,
    )
    return {
        "ai_game_brief": result,
        "node_metadata": [*state.get("node_metadata", []), metadata],
    }


def plan_article_outline(state: GameArticleState) -> GameArticleState:
    """根据研究、分析和可选 AI-game brief 规划公众号文章大纲。"""

    if "outline_input" in state:
        return {"outline": state["outline_input"]}

    agent = build_default_registry().get("game_industry_analyst")
    ai_game_brief = state.get("ai_game_brief")
    result, metadata = invoke_agent_json(
        node_name="plan_article_outline",
        agent=agent,
        user_payload={
            "topic": state["selected_topic"].model_dump(mode="json"),
            "research_note": state["research_note"].model_dump(mode="json"),
            "analysis_brief": state["analysis_brief"],
            "ai_game_brief": ai_game_brief.model_dump(mode="json") if ai_game_brief else None,
        },
        output_model=_OutlineOutput,
    )
    return {
        "outline": result.outline,
        "node_metadata": [*state.get("node_metadata", []), metadata],
    }


class _AnalysisBriefOutput(BaseModel):
    """兼容结构化 brief 校验的内部输出模型。"""

    brief: str


class _OutlineOutput(BaseModel):
    """大纲规划节点的内部结构化输出。"""

    outline: list[str] = Field(min_length=1)
