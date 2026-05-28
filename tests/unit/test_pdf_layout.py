from __future__ import annotations

from game_wechat_agent.workflows.game_article.nodes.pdf import (
    _extract_target_heading,
    _inline_image_insertions,
    _publish_markdown_blocks,
)
from game_wechat_agent.workflows.game_article.state import GeneratedImageAsset


def test_extract_target_heading_from_image_prompt() -> None:
    prompt = "正文配图1，适合插入“自动匹配，是在把房间制的自由换成效率”小节开头之后"

    assert _extract_target_heading(prompt) == "自动匹配，是在把房间制的自由换成效率"


def test_inline_image_insertions_match_target_heading() -> None:
    blocks = _publish_markdown_blocks(
        """
# 标题

开头。

## 自动匹配，是在把房间制的自由换成效率

这一段解释自动匹配。

## 地图常驻加轮换，是在给青春做排班表

这一段解释地图轮换。
"""
    )
    asset = GeneratedImageAsset(
        role="inline",
        prompt="正文配图1，适合插入“地图常驻加轮换，是在给青春做排班表”小节之后",
        size="1536x1024",
        provider="openai_compatible",
        model="gpt-image-2",
        output_path="image.png",
    )

    insertions = _inline_image_insertions(blocks, [asset])

    assert insertions == {5: [asset]}
