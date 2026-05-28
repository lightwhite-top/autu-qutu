import pytest

from game_wechat_agent.config.settings import AppSettings


def test_settings_load_without_llm_until_provider_is_used() -> None:
    settings = AppSettings(_env_file=None)

    assert settings.missing_llm_credentials == ["LLM_API_BASE", "LLM_API_KEY"]
    with pytest.raises(ValueError, match="缺少必要的大模型配置"):
        _ = settings.provider_settings


def test_settings_can_resolve_bocha_without_llm_credentials() -> None:
    settings = AppSettings(_env_file=None, BOCHA_API_KEY="bocha-key")

    assert settings.bocha_configured is True
    assert settings.bocha_settings.api_key == "bocha-key"


def test_settings_resolves_model_profiles() -> None:
    settings = AppSettings(
        _env_file=None,
        LLM_API_BASE="https://provider.example/v1",
        LLM_API_KEY="test-key",
        LLM_REASONING_MODEL="reasoner",
    )

    assert settings.model_profiles.reasoning == "reasoner"
    assert settings.model_profiles.writing == "reasoner"
    assert settings.provider_settings.api_key == "test-key"


def test_image_settings_fallback_to_llm_provider() -> None:
    settings = AppSettings(
        _env_file=None,
        LLM_API_BASE="https://provider.example/v1",
        LLM_API_KEY="test-key",
        LLM_REASONING_MODEL="gpt-5.5",
        IMAGE_PROVIDER="openai_compatible",
        IMAGE_MODEL="gpt-image-2",
    )

    assert str(settings.image_settings.api_base) == "https://provider.example/v1"
    assert settings.image_settings.api_key == "test-key"
    assert settings.image_settings.model == "gpt-image-2"


def test_bocha_settings_require_api_key() -> None:
    settings = AppSettings(
        _env_file=None,
        LLM_API_BASE="https://provider.example/v1",
        LLM_API_KEY="test-key",
        LLM_REASONING_MODEL="gpt-5.5",
    )

    assert settings.bocha_configured is False
    with pytest.raises(ValueError, match="BOCHA_API_KEY"):
        _ = settings.bocha_settings


def test_bocha_settings_resolve_defaults() -> None:
    settings = AppSettings(
        _env_file=None,
        LLM_API_BASE="https://provider.example/v1",
        LLM_API_KEY="test-key",
        LLM_REASONING_MODEL="gpt-5.5",
        BOCHA_API_KEY="bocha-key",
    )

    assert settings.bocha_configured is True
    assert settings.bocha_settings.api_key == "bocha-key"
    assert str(settings.bocha_settings.api_base) == "https://api.bochaai.com/v1/web-search"
    assert settings.bocha_settings.count == 8
