"""第三方大模型和图片接口的配置模型。"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, Field, HttpUrl


class LLMProvider(StrEnum):
    """支持的大模型供应商类型。

    默认使用 `openai_compatible`，因为很多第三方服务使用兼容
    OpenAI chat completions 的接口形态，但会提供自己的 base URL 和模型名。
    """

    OPENAI_COMPATIBLE = "openai_compatible"


class ProviderSettings(BaseModel):
    """已配置语言模型供应商的连接设置。"""

    provider: LLMProvider = LLMProvider.OPENAI_COMPATIBLE
    api_base: HttpUrl
    api_key: str = Field(min_length=1)
    timeout_seconds: int = Field(default=60, ge=1)
    max_retries: int = Field(default=2, ge=0)


class ImageProviderSettings(BaseModel):
    """可选的图片生成供应商设置。"""

    provider: str | None = None
    api_base: HttpUrl | None = None
    api_key: str | None = None
    model: str | None = None

    @property
    def is_configured(self) -> bool:
        """判断图片供应商配置是否足够用于运行时调用。"""

        return bool(self.provider and self.api_key and self.model)


class BochaSettings(BaseModel):
    """博查搜索接口配置。"""

    api_key: str = Field(min_length=1)
    api_base: HttpUrl
    count: int = Field(default=8, ge=1, le=50)
    freshness: str = "oneWeek"
    summary: bool = True
    timeout_seconds: int = Field(default=60, ge=1)
