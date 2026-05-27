"""工作流节点使用的人工审核辅助函数。"""

from __future__ import annotations

from game_wechat_agent.workflows.common.state import HumanReviewRequest


def build_topic_review_request(options: list[str]) -> HumanReviewRequest:
    """创建选题确认的审核载荷。"""

    return HumanReviewRequest(
        review_type="topic_selection",
        title="选择本次公众号文章选题",
        summary="请从候选游戏行业热点中选择一个进入研究和写作流程。",
        options=options,
    )


def build_final_review_request(summary: str, risks: list[str]) -> HumanReviewRequest:
    """创建最终发布包确认的审核载荷。"""

    return HumanReviewRequest(
        review_type="final_package",
        title="确认最终公众号发布包",
        summary=summary,
        risks=risks,
    )
