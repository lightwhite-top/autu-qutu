"""风险审核和最终文章包组装节点。"""

from __future__ import annotations

from game_wechat_agent.agents.registry import build_default_registry
from game_wechat_agent.workflows.game_article.state import ArticlePackage, GameArticleState


def review_article_package(state: GameArticleState) -> GameArticleState:
    """在最终人工确认前审核文章风险。"""

    review_prompt = build_default_registry().get("risk_reviewer").load_prompt()
    findings = [
        "需要确认所有热点信息均来自可公开访问来源。",
        "涉及社区争议时应避免给未证实动机下结论。",
        f"review_prompt={review_prompt.splitlines()[0] if review_prompt else 'RiskReviewer'}",
    ]
    return {"review_findings": findings}


def build_final_package(state: GameArticleState) -> GameArticleState:
    """组装供人工审核或导出的结构化最终文章包。"""

    topic = state["selected_topic"]
    note = state["research_note"]
    image_plan = state["image_plan"]
    package = ArticlePackage(
        selected_topic=topic.title,
        title_candidates=[
            f"{topic.title}：游戏行业真正该看的不只是热闹",
            f"从{topic.title}看游戏市场的新变化",
        ],
        summary=topic.summary,
        markdown_draft=state["article_draft"],
        cover_image_prompt=str(image_plan["cover"]),
        inline_image_prompts=[str(item) for item in image_plan.get("inline", [])],
        sources=note.sources,
        review_findings=state.get("review_findings", []),
        unresolved_risks=["需要人工确认真实浏览器/搜索采集来源覆盖是否充分。"],
    )
    return {"final_package": package}
