"""已选游戏行业选题的研究节点。"""

from __future__ import annotations

from game_wechat_agent.workflows.common.state import SourceReference
from game_wechat_agent.workflows.game_article.state import GameArticleState, ResearchNote


def research_selected_topic(state: GameArticleState) -> GameArticleState:
    """为已选选题创建结构化研究材料。"""

    topic = state["selected_topic"]
    sources = [
        SourceReference(
            title=source_title,
            source=source_title,
            confidence=0.6,
        )
        for source_title in topic.source_titles
    ]
    note = ResearchNote(
        topic_title=topic.title,
        key_facts=[
            topic.summary,
            f"选题评分为 {topic.score.total:.2f}，适合从游戏行业结构变化角度展开。",
        ],
        sources=sources,
        open_questions=["需要在真实浏览器检索接入后补充更多一手来源。"],
    )
    return {"research_note": note}
