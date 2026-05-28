"""自动文章流程的最终展示结果组装节点。"""

from __future__ import annotations

from game_wechat_agent.workflows.game_article.state import ArticleResult, GameArticleState


def build_article_result(state: GameArticleState) -> GameArticleState:
    """组装自动流程直接展示的文章草稿结果。

    该节点不做风险审核、不生成发布包，只把写作、图片提示词和来源集中放到
    `article_result`，方便 LangGraph Studio 和 CLI 在最后一步直接查看文章。
    """

    topic = state["selected_topic"]
    article = state["article_output"]
    image_plan = state["image_plan"]
    research_note = state["research_note"]
    return {
        "article_result": ArticleResult(
            selected_topic=topic.title,
            title_candidates=article.title_candidates,
            summary=article.summary,
            markdown_draft=article.markdown,
            cover_image_prompt=image_plan.cover,
            inline_image_prompts=image_plan.inline,
            generated_images=state.get("generated_images", []),
            sources=research_note.sources,
            pdf_path=state.get("pdf_path"),
        )
    }
