"""图片提示词规划节点。"""

from __future__ import annotations

from game_wechat_agent.agents.registry import build_default_registry
from game_wechat_agent.workflows.game_article.state import GameArticleState


def generate_image_plan(state: GameArticleState) -> GameArticleState:
    """通过视觉规划 Agent 生成封面和文中配图提示词。"""

    visual_prompt = build_default_registry().get("visual_director").load_prompt()
    topic = state["selected_topic"]
    cover = (
        "微信公众号封面图，游戏行业分析风格，聚焦"
        f"“{topic.title}”，避免使用具体厂商商标，强调数据、玩家讨论和产业观察。"
    )
    return {
        "image_plan": {
            "cover": cover,
            "inline": [
                "信息图风格：热点来源、玩家讨论、行业影响三层结构。",
                "简洁插图风格：产品更新、社区反馈、商业判断之间的关系。",
            ],
            "prompt_source": visual_prompt.splitlines()[0] if visual_prompt else "VisualDirector",
        }
    }
