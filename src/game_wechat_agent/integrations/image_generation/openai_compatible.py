"""OpenAI 兼容图片生成客户端。"""

from __future__ import annotations

import httpx
from pydantic import BaseModel

from game_wechat_agent.config.providers import ImageProviderSettings


class ImageGenerationResult(BaseModel):
    """图片生成接口返回的最小结构。"""

    raw: dict[str, object]


class OpenAICompatibleImageClient:
    """复用 LLM base/key 的 OpenAI 兼容图片生成客户端。"""

    def __init__(self, settings: ImageProviderSettings, timeout_seconds: int = 120) -> None:
        if not settings.is_configured or settings.api_base is None or settings.api_key is None:
            raise ValueError("图片生成配置不完整：需要 IMAGE_PROVIDER、IMAGE_MODEL 和 LLM_API_*。")
        self._settings = settings
        self._timeout_seconds = timeout_seconds

    @property
    def endpoint(self) -> str:
        """返回当前图片生成请求地址，便于排障时确认接口路径。"""

        assert self._settings.api_base is not None
        return str(self._settings.api_base).rstrip("/") + "/images/generations"

    def generate(self, prompt: str, *, size: str = "1024x1024") -> ImageGenerationResult:
        """调用真实图片生成 API。"""

        payload = {
            "model": self._settings.model,
            "prompt": prompt,
            "size": size,
        }
        headers = {"Authorization": f"Bearer {self._settings.api_key}"}
        with httpx.Client(timeout=self._timeout_seconds) as client:
            response = client.post(self.endpoint, json=payload, headers=headers)
            response.raise_for_status()
        return ImageGenerationResult(raw=response.json())
