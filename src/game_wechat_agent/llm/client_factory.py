"""轻量的供应商无关客户端工厂。

这里先解析并集中保存连接参数，避免节点代码到处拼接 base URL、key 和模型名。
真实请求由 `OpenAICompatibleChatClient` 负责发出。
"""

from __future__ import annotations

from dataclasses import dataclass

import httpx

from game_wechat_agent.config.providers import ProviderSettings
from game_wechat_agent.llm.model_profiles import ModelProfileName, ModelProfiles


@dataclass(frozen=True)
class ModelClientSpec:
    """工作流节点解析后的模型客户端参数。"""

    api_base: str
    api_key: str
    model: str
    timeout_seconds: int
    max_retries: int


class ModelClientFactory:
    """按任务解析模型客户端参数，避免在全局暴露密钥。"""

    def __init__(self, provider: ProviderSettings, profiles: ModelProfiles) -> None:
        self._provider = provider
        self._profiles = profiles

    def spec_for(self, profile: ModelProfileName) -> ModelClientSpec:
        """返回指定任务配置对应的客户端参数。"""

        return ModelClientSpec(
            api_base=str(self._provider.api_base),
            api_key=self._provider.api_key,
            model=self._profiles.get(profile),
            timeout_seconds=self._provider.timeout_seconds,
            max_retries=self._provider.max_retries,
        )


class OpenAICompatibleChatClient:
    """OpenAI 兼容 chat completions 客户端。"""

    def __init__(self, spec: ModelClientSpec) -> None:
        self._spec = spec

    def complete(self, messages: list[dict[str, str]]) -> str:
        """调用真实第三方 API 并返回第一条文本结果。"""

        endpoint = self._spec.api_base.rstrip("/") + "/chat/completions"
        payload = {
            "model": self._spec.model,
            "messages": messages,
            "temperature": 0.2,
        }
        headers = {"Authorization": f"Bearer {self._spec.api_key}"}
        with httpx.Client(timeout=self._spec.timeout_seconds) as client:
            response = client.post(endpoint, json=payload, headers=headers)
            response.raise_for_status()
        data = response.json()
        return str(data["choices"][0]["message"]["content"])
