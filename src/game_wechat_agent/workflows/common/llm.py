"""工作流节点共享的大模型调用辅助。"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from json import JSONDecoder

from pydantic import BaseModel, ValidationError

from game_wechat_agent.agents.base import AgentDefinition
from game_wechat_agent.config.settings import AppSettings, load_settings
from game_wechat_agent.llm.client_factory import ModelClientFactory, OpenAICompatibleChatClient
from game_wechat_agent.workflows.common.state import NodeExecutionMetadata


class WorkflowLLMError(RuntimeError):
    """工作流节点调用或解析大模型响应失败时抛出的错误。"""


logger = logging.getLogger(__name__)

_NODE_PURPOSES: dict[str, str] = {
    "plan_game_hotspot_queries": "根据游戏名生成近期热点搜索关键词",
    "select_topic_with_model": "从候选热点中自动挑选最有爆点的文章选题",
    "build_analysis_brief": "把资料整理成文章观点和分析框架",
    "enrich_ai_game_signal": "补充 AI/技术相关的游戏行业信号",
    "plan_article_outline": "规划公众号文章大纲和段落顺序",
    "write_article_draft": "撰写可直接发布的公众号正文",
    "generate_image_plan": "规划封面图和正文配图提示词",
    "review_article_package": "审核文章事实、来源和发布风险",
    "smoke_workflow_llm": "测试工作流模型结构化输出能力",
}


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
    for attempt in range(spec.max_retries + 1):
        logger.info(
            "LLM 节点开始：node=%s purpose=%s agent=%s model=%s attempt=%s/%s",
            node_name,
            _NODE_PURPOSES.get(node_name, "调用模型生成结构化结果"),
            agent.name,
            spec.model,
            attempt + 1,
            spec.max_retries + 1,
        )
        content = client.complete(messages)
        try:
            parsed = output_model.model_validate_json(_extract_json_object(content))
            logger.info(
                "LLM 节点完成：node=%s purpose=%s agent=%s schema=%s",
                node_name,
                _NODE_PURPOSES.get(node_name, "调用模型生成结构化结果"),
                agent.name,
                output_model.__name__,
            )
            return parsed, NodeExecutionMetadata(
                node=node_name,
                agent=agent.name,
                model_profile=str(agent.model_profile),
                output_schema=output_model.__name__,
                external_call=True,
            )
        except (ValidationError, ValueError) as exc:
            last_error = exc
            logger.warning("LLM 节点输出校验失败：node=%s error=%s", node_name, exc)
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


def _extract_json_object(content: str) -> str:
    """从模型回复中提取第一个 JSON 对象。

    部分 OpenAI 兼容供应商会把 `<think>...</think>` 或解释文字拼在 JSON 前后。
    工作流节点只关心结构化结果，因此这里做宽容提取，避免可恢复的格式噪声
    触发整条文章链路重试。
    """

    stripped = content.strip()
    if "</think>" in stripped:
        stripped = stripped.split("</think>", 1)[1].strip()
    if stripped.startswith("```"):
        lines = stripped.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        stripped = "\n".join(lines).strip()
    if stripped.startswith("{"):
        return stripped

    start = stripped.find("{")
    if start == -1:
        return stripped

    candidate = stripped[start:]
    decoder = JSONDecoder()
    try:
        _, end = decoder.raw_decode(candidate)
    except ValueError:
        return candidate
    return candidate[:end]
