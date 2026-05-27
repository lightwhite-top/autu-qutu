"""项目内运行时 Agent 的基础模型。"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from game_wechat_agent.llm.model_profiles import ModelProfileName


@dataclass(frozen=True)
class AgentDefinition:
    """专属工作流 Agent 的运行时定义。

    name 是工作流节点使用的稳定内部名称；prompt_path 指向仓库内 prompt；
    model_profile 决定该 Agent 默认使用哪类模型配置。
    """

    name: str
    role: str
    prompt_path: Path
    model_profile: ModelProfileName

    def load_prompt(self) -> str:
        """从源码仓库读取 Agent prompt。"""

        return self.prompt_path.read_text(encoding="utf-8")
