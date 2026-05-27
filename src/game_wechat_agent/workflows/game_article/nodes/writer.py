"""文章起草节点。"""

from __future__ import annotations

from game_wechat_agent.agents.registry import build_default_registry
from game_wechat_agent.workflows.game_article.state import GameArticleState


def write_article_draft(state: GameArticleState) -> GameArticleState:
    """使用专属写作 Agent prompt 起草 Markdown 文章。"""

    writer_prompt = build_default_registry().get("wechat_longform_writer").load_prompt()
    topic = state["selected_topic"]
    outline = state["outline"]
    title = f"{topic.title}：游戏行业真正该看的不只是热闹"
    body = [
        f"# {title}",
        "",
        f"> 本文基于当前公开信息和可追溯来源，讨论“{topic.title}”背后的行业含义。",
        "",
    ]
    for index, section in enumerate(outline, start=1):
        body.extend(
            [
                f"## {index}. {section}",
                "",
                "这里应结合真实检索资料展开论证，避免用未经证实的信息替代事实。",
                "",
            ]
        )
    body.append(f"<!-- prompt: {writer_prompt.splitlines()[0] if writer_prompt else 'writer'} -->")
    return {"article_draft": "\n".join(body)}
