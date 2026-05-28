"""工作流节点共享的大模型调用辅助。"""

from __future__ import annotations

import json
from collections.abc import Callable

from pydantic import BaseModel, ValidationError

from game_wechat_agent.agents.base import AgentDefinition
from game_wechat_agent.config.settings import AppSettings, load_settings
from game_wechat_agent.llm.client_factory import ModelClientFactory, OpenAICompatibleChatClient
from game_wechat_agent.workflows.common.state import NodeExecutionMetadata


class WorkflowLLMError(RuntimeError):
    """工作流节点调用或解析大模型响应失败时抛出的错误。"""


def invoke_agent_json[ModelT: BaseModel](
    *,
    node_name: str,
    agent: AgentDefinition,
    user_payload: dict[str, object],
    output_model: type[ModelT],
    settings_loader: Callable[[], AppSettings] = load_settings,
) -> tuple[ModelT, NodeExecutionMetadata]:
    """调用项目内 Agent prompt，并把模型响应解析为指定 Pydantic 模型。

    节点只需要关心业务输入和输出模型；provider、profile、prompt 加载和
    结构化 JSON 修复都集中在这里，避免每个节点重复处理。
    """

    settings = settings_loader()
    factory = ModelClientFactory(settings.provider_settings, settings.model_profiles)
    spec = factory.spec_for(agent.model_profile)
    client = OpenAICompatibleChatClient(spec)
    schema = output_model.model_json_schema()
    messages = [
        {
            "role": "system",
            "content": (
                agent.load_prompt()
                + "\n\n请只返回一个 JSON 对象，不要使用 Markdown 代码块。"
                + f"\nJSON Schema: {json.dumps(schema, ensure_ascii=False)}"
            ),
        },
        {
            "role": "user",
            "content": json.dumps(user_payload, ensure_ascii=False, default=str),
        },
    ]

    last_error: Exception | None = None
    for _attempt in range(spec.max_retries + 1):
        content = client.complete(messages)
        try:
            parsed = output_model.model_validate_json(_strip_json_markers(content))
            return parsed, NodeExecutionMetadata(
                node=node_name,
                agent=agent.name,
                model_profile=str(agent.model_profile),
                output_schema=output_model.__name__,
                external_call=True,
            )
        except (ValidationError, ValueError) as exc:
            last_error = exc
            messages.append({"role": "assistant", "content": content})
            messages.append(
                {
                    "role": "user",
                    "content": (
                        "上一次输出无法通过结构化校验。请严格返回符合 schema 的 JSON 对象，"
                        f"不要添加解释。错误：{exc}"
                    ),
                }
            )

    raise WorkflowLLMError(f"节点 {node_name} 的模型输出无法解析：{last_error}") from last_error


def _strip_json_markers(content: str) -> str:
    """移除常见 Markdown JSON 代码块包裹。"""

    stripped = content.strip()
    if stripped.startswith("```"):
        lines = stripped.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        stripped = "\n".join(lines).strip()
    return stripped
