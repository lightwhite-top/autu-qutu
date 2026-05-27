"""微信公众号长文写作 Agent 的命名入口。"""

from game_wechat_agent.agents.base import AgentDefinition
from game_wechat_agent.agents.registry import build_default_registry


def get_agent() -> AgentDefinition:
    """返回已注册的微信公众号长文写作 Agent 定义。"""

    return build_default_registry().get("wechat_longform_writer")
