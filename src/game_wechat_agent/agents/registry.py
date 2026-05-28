"""项目内专属 Agent 注册表。"""

from __future__ import annotations

from pathlib import Path

from game_wechat_agent.agents.base import AgentDefinition
from game_wechat_agent.llm.model_profiles import ModelProfileName

PROMPT_ROOT = Path(__file__).resolve().parents[1] / "prompts" / "agents"


class AgentRegistry:
    """把工作流节点映射到专属 Agent 定义的查找表。"""

    def __init__(self, definitions: dict[str, AgentDefinition]) -> None:
        self._definitions = definitions

    def get(self, name: str) -> AgentDefinition:
        """按稳定名称返回 Agent 定义。"""

        try:
            return self._definitions[name]
        except KeyError as exc:
            raise KeyError(f"未知 Agent：{name}") from exc

    def names(self) -> tuple[str, ...]:
        """按稳定顺序返回已注册 Agent 名称。"""

        return tuple(sorted(self._definitions))


def _definition(
    name: str,
    role: str,
    prompt_file: str,
    model_profile: ModelProfileName,
) -> AgentDefinition:
    return AgentDefinition(
        name=name,
        role=role,
        prompt_path=PROMPT_ROOT / prompt_file,
        model_profile=model_profile,
    )


def build_default_registry() -> AgentRegistry:
    """构造当前所有工作流共用的默认 Agent 注册表。"""

    return AgentRegistry(
        {
            "game_industry_analyst": _definition(
                "game_industry_analyst",
                "大纲生成前的游戏行业深度分析。",
                "game_industry_analyst.md",
                ModelProfileName.REASONING,
            ),
            "search_query_planner": _definition(
                "search_query_planner",
                "根据游戏名规划近期热点搜索关键词。",
                "search_query_planner.md",
                ModelProfileName.SCREENING,
            ),
            "topic_selector": _definition(
                "topic_selector",
                "从搜索候选热点中自动选择最适合写作的选题。",
                "topic_selector.md",
                ModelProfileName.SCREENING,
            ),
            "wechat_longform_writer": _definition(
                "wechat_longform_writer",
                "微信公众号长文起草与润色。",
                "wechat_longform_writer.md",
                ModelProfileName.WRITING,
            ),
            "ai_game_signal_researcher": _definition(
                "ai_game_signal_researcher",
                "AI 与游戏交叉信号补充。",
                "ai_game_signal_researcher.md",
                ModelProfileName.REASONING,
            ),
            "visual_director": _definition(
                "visual_director",
                "封面和文中配图提示词规划。",
                "visual_director.md",
                ModelProfileName.IMAGE_PROMPTING,
            ),
            "risk_reviewer": _definition(
                "risk_reviewer",
                "事实、来源、版权和语气审核。",
                "risk_reviewer.md",
                ModelProfileName.REVIEW,
            ),
        }
    )
