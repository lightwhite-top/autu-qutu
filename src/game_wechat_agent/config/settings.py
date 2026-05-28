"""基于环境变量的应用配置。

真实凭证只允许来自环境变量或本地 `.env` 文件。这里需要尽早失败，
避免工作流进入节点后才发现外部服务配置错误。
"""

from __future__ import annotations

from pydantic import Field, HttpUrl, SecretStr, TypeAdapter
from pydantic_settings import BaseSettings, SettingsConfigDict

from game_wechat_agent.config.providers import (
    BochaSettings,
    ImageProviderSettings,
    LLMProvider,
    ProviderSettings,
)
from game_wechat_agent.llm.model_profiles import ModelProfiles

HTTP_URL_ADAPTER: TypeAdapter[HttpUrl] = TypeAdapter(HttpUrl)


class AppSettings(BaseSettings):
    """从环境变量加载的应用设置。"""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    llm_provider: LLMProvider = Field(default=LLMProvider.OPENAI_COMPATIBLE, alias="LLM_PROVIDER")
    llm_api_base: HttpUrl | None = Field(default=None, alias="LLM_API_BASE")
    llm_api_key: SecretStr | None = Field(default=None, alias="LLM_API_KEY")
    llm_timeout_seconds: int = Field(default=60, ge=1, alias="LLM_TIMEOUT_SECONDS")
    llm_max_retries: int = Field(default=2, ge=0, alias="LLM_MAX_RETRIES")

    llm_screening_model: str | None = Field(default=None, alias="LLM_SCREENING_MODEL")
    llm_reasoning_model: str | None = Field(default=None, alias="LLM_REASONING_MODEL")
    llm_writing_model: str | None = Field(default=None, alias="LLM_WRITING_MODEL")
    llm_review_model: str | None = Field(default=None, alias="LLM_REVIEW_MODEL")
    llm_image_prompting_model: str | None = Field(default=None, alias="LLM_IMAGE_PROMPTING_MODEL")

    image_provider: str | None = Field(default=None, alias="IMAGE_PROVIDER")
    image_model: str | None = Field(default=None, alias="IMAGE_MODEL")

    bocha_api_key: SecretStr | None = Field(default=None, alias="BOCHA_API_KEY")
    bocha_api_base: HttpUrl | None = Field(
        default=None,
        alias="BOCHA_API_BASE",
    )
    bocha_count: int = Field(default=8, ge=1, le=50, alias="BOCHA_COUNT")
    bocha_freshness: str = Field(default="oneWeek", alias="BOCHA_FRESHNESS")
    bocha_summary: bool = Field(default=True, alias="BOCHA_SUMMARY")

    @property
    def missing_llm_credentials(self) -> list[str]:
        """返回缺失的大模型配置项，供 CLI 和运行时节点生成明确错误。"""

        missing = []
        if self.llm_api_base is None:
            missing.append("LLM_API_BASE")
        if self.llm_api_key is None or not self.llm_api_key.get_secret_value():
            missing.append("LLM_API_KEY")
        return missing

    @property
    def provider_settings(self) -> ProviderSettings:
        """构造客户端工厂使用的供应商配置。"""

        missing = self.missing_llm_credentials
        if missing:
            joined = ", ".join(missing)
            raise ValueError(f"缺少必要的大模型配置：{joined}")
        assert self.llm_api_base is not None
        assert self.llm_api_key is not None
        return ProviderSettings(
            provider=self.llm_provider,
            api_base=self.llm_api_base,
            api_key=self.llm_api_key.get_secret_value(),
            timeout_seconds=self.llm_timeout_seconds,
            max_retries=self.llm_max_retries,
        )

    @property
    def model_profiles(self) -> ModelProfiles:
        """返回按任务拆分的模型配置。"""

        return ModelProfiles.from_optional_values(
            screening=self.llm_screening_model,
            reasoning=self.llm_reasoning_model,
            writing=self.llm_writing_model,
            review=self.llm_review_model,
            image_prompting=self.llm_image_prompting_model,
        )

    @property
    def image_settings(self) -> ImageProviderSettings:
        """返回可选图片供应商配置。

        图片生成和文本模型使用同一个 OpenAI 兼容服务，图片侧固定复用
        `LLM_API_BASE` 和 `LLM_API_KEY`，不再提供独立图片 base/key 配置。
        """

        return ImageProviderSettings(
            provider=self.image_provider,
            api_base=self.llm_api_base,
            api_key=self.llm_api_key.get_secret_value() if self.llm_api_key else None,
            model=self.image_model,
        )

    @property
    def bocha_configured(self) -> bool:
        """判断博查搜索是否已经配置 API key。"""

        return bool(self.bocha_api_key and self.bocha_api_key.get_secret_value())

    @property
    def bocha_settings(self) -> BochaSettings:
        """返回博查搜索配置；缺少 key 时给出明确错误。"""

        if not self.bocha_configured or self.bocha_api_key is None:
            raise ValueError("缺少博查搜索配置：BOCHA_API_KEY")
        api_base = self.bocha_api_base or HTTP_URL_ADAPTER.validate_python(
            "https://api.bochaai.com/v1/web-search"
        )
        return BochaSettings(
            api_key=self.bocha_api_key.get_secret_value(),
            api_base=api_base,
            count=self.bocha_count,
            freshness=self.bocha_freshness,
            summary=self.bocha_summary,
            timeout_seconds=self.llm_timeout_seconds,
        )


def load_settings() -> AppSettings:
    """从进程环境和可选本地 `.env` 加载配置。"""

    return AppSettings()
