"""文章起草节点。"""

from __future__ import annotations

from game_wechat_agent.agents.registry import build_default_registry
from game_wechat_agent.workflows.common.llm import invoke_agent_json
from game_wechat_agent.workflows.game_article.state import ArticleDraft, GameArticleState


def write_article_draft(state: GameArticleState) -> GameArticleState:
    """使用专属写作 Agent prompt 起草结构化 Markdown 文章。"""

    if "article_output_input" in state:
        output = _normalize_publish_article(state["article_output_input"], state)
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
    output = _normalize_publish_article(output, state)
    return {
        "article_output": output,
        "article_draft": output.markdown,
        "node_metadata": [*state.get("node_metadata", []), metadata],
    }


def _normalize_publish_article(
    article: ArticleDraft,
    state: GameArticleState,
) -> ArticleDraft:
    """把模型输出兜底清洗成可直接发布的正文 Markdown。

    早期 prompt 曾要求输出标题候选、来源映射、写作风险等内部栏目；这里保留
    结构化字段给系统使用，但从 `markdown` 中移除这些工作台材料，避免污染最终 PDF。
    """

    title = (
        article.title_candidates[0]
        if article.title_candidates
        else state["selected_topic"].title
    )
    markdown = _extract_publish_markdown(article.markdown).strip()
    if not markdown.startswith("# "):
        markdown = f"# {title}\n\n{markdown}"
    return article.model_copy(update={"markdown": markdown})


def _extract_publish_markdown(markdown: str) -> str:
    """优先提取“正文草稿/正文”段落，并截断内部说明栏目。"""

    lines = markdown.splitlines()
    start_index = 0
    for index, line in enumerate(lines):
        stripped = line.strip()
        if stripped in {"## 正文草稿", "## 正文", "# 正文草稿", "# 正文"}:
            start_index = index + 1
            break

    stop_headers = {
        "## 关键事实与来源映射",
        "## 视觉重点建议",
        "## 写作风险",
        "## 待人工确认",
        "## 图片提示词",
        "## 来源",
        "## 标题候选",
        "## 推荐标题",
        "## 文章摘要",
    }
    publish_lines: list[str] = []
    for line in lines[start_index:]:
        if line.strip() in stop_headers and publish_lines:
            break
        if line.strip() in {"## 标题候选", "## 推荐标题", "## 文章摘要"}:
            continue
        publish_lines.append(line)
    return "\n".join(publish_lines)
