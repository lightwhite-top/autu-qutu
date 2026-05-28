"""文章起草节点。"""

from __future__ import annotations

from game_wechat_agent.agents.registry import build_default_registry
from game_wechat_agent.workflows.common.llm import invoke_agent_json
from game_wechat_agent.workflows.game_article.state import ArticleDraft, GameArticleState


def write_article_draft(state: GameArticleState) -> GameArticleState:
    """使用专属写作 Agent prompt 起草结构化 Markdown 文章。"""

    if "article_output_input" in state:
        output = state["article_output_input"]
        return {"article_output": output, "article_draft": output.markdown}

    agent = build_default_registry().get("wechat_longform_writer")
    ai_game_brief = state.get("ai_game_brief")
    output, metadata = invoke_agent_json(
        node_name="write_article_draft",
        agent=agent,
        user_payload={
            "topic": state["selected_topic"].model_dump(mode="json"),
            "research_note": state["research_note"].model_dump(mode="json"),
            "analysis_brief": state["analysis_brief"],
            "ai_game_brief": ai_game_brief.model_dump(mode="json") if ai_game_brief else None,
            "outline": state["outline"],
        },
        output_model=ArticleDraft,
    )
    return {
        "article_output": output,
        "article_draft": output.markdown,
        "node_metadata": [*state.get("node_metadata", []), metadata],
    }
