"""命令行入口。"""

from __future__ import annotations

import httpx
import typer
from pydantic import BaseModel, ValidationError
from rich import print

from game_wechat_agent.agents.registry import build_default_registry
from game_wechat_agent.config.settings import AppSettings, load_settings
from game_wechat_agent.integrations.image_generation.openai_compatible import (
    OpenAICompatibleImageClient,
)
from game_wechat_agent.integrations.search.base import (
    DEFAULT_GAME_HOTSPOT_QUERIES,
    SearchHotspotCollector,
)
from game_wechat_agent.integrations.search.bocha import BochaSearchClient
from game_wechat_agent.llm.client_factory import ModelClientFactory, OpenAICompatibleChatClient
from game_wechat_agent.llm.model_profiles import ModelProfileName
from game_wechat_agent.workflows.common.llm import invoke_agent_json

app = typer.Typer(help="游戏行业微信公众号文章工作流工具。")


class _WorkflowSmokeResult(BaseModel):
    """工作流 LLM helper 烟测使用的最小结构化输出。"""

    message: str


def _load_settings_or_exit() -> AppSettings:
    """加载配置；失败时给出面向开发者的中文提示。"""

    try:
        return load_settings()
    except ValidationError as exc:
        print("[red]配置校验失败：请检查 .env 或环境变量。[/red]")
        for error in exc.errors():
            print(f"- {error['msg']}")
        raise typer.Exit(code=1) from exc


@app.command()
def check_config() -> None:
    """校验运行时配置，但不调用外部供应商。"""

    settings = _load_settings_or_exit()
    print(
        {
            "llm_provider": settings.llm_provider,
            "api_base": str(settings.provider_settings.api_base),
            "profiles": settings.model_profiles.model_dump(),
            "image_configured": settings.image_settings.is_configured,
            "bocha_configured": settings.bocha_configured,
        }
    )


@app.command()
def smoke_llm() -> None:
    """使用真实第三方 API 做一次最小连通性测试。"""

    settings = _load_settings_or_exit()
    factory = ModelClientFactory(settings.provider_settings, settings.model_profiles)
    client = OpenAICompatibleChatClient(factory.spec_for(ModelProfileName.REASONING))
    content = client.complete(
        [
            {
                "role": "system",
                "content": "你是一个连通性测试助手，只返回简短中文。",
            },
            {
                "role": "user",
                "content": "请回复：配置可用。",
            },
        ]
    )
    print({"response": content})


@app.command()
def smoke_workflow_llm() -> None:
    """通过工作流 LLM helper 做一次真实结构化调用测试。"""

    agent = build_default_registry().get("game_industry_analyst")
    result, metadata = invoke_agent_json(
        node_name="smoke_workflow_llm",
        agent=agent,
        user_payload={"instruction": "请返回 JSON：{\"message\":\"配置可用\"}"},
        output_model=_WorkflowSmokeResult,
    )
    print({"response": result.model_dump(), "metadata": metadata.model_dump()})


@app.command()
def smoke_image(timeout: int = typer.Option(300, help="图片生成请求超时时间，单位：秒。")) -> None:
    """使用真实图片 API 做一次最小连通性测试。"""

    settings = _load_settings_or_exit()
    client = OpenAICompatibleImageClient(settings.image_settings, timeout_seconds=timeout)
    print({"endpoint": client.endpoint, "model": settings.image_settings.model, "timeout": timeout})
    try:
        result = client.generate(
            "一张简洁的游戏行业分析文章封面图，包含数据图表、玩家讨论气泡和游戏手柄元素。"
        )
    except httpx.ReadTimeout as exc:
        print("[red]图片接口请求已发起，但等待响应超时。[/red]")
        raise typer.Exit(code=1) from exc
    except httpx.HTTPStatusError as exc:
        print(f"[red]图片接口返回 HTTP 错误：{exc.response.status_code}[/red]")
        print(exc.response.text[:1000])
        raise typer.Exit(code=1) from exc
    print({"image_response_keys": sorted(result.raw.keys())})


@app.command()
def smoke_bocha() -> None:
    """使用真实博查 API 做一次最小搜索测试。"""

    settings = _load_settings_or_exit()
    try:
        client = BochaSearchClient(settings.bocha_settings)
    except ValueError as exc:
        print(f"[red]{exc}[/red]")
        raise typer.Exit(code=1) from exc
    results = client.search(DEFAULT_GAME_HOTSPOT_QUERIES[0])
    print(
        {
            "query": DEFAULT_GAME_HOTSPOT_QUERIES[0].query,
            "count": len(results),
            "items": [
                {
                    "source": item.source,
                    "title": item.title,
                    "url": str(item.url) if item.url else None,
                }
                for item in results[:5]
            ],
        }
    )


@app.command()
def collect_hotspots() -> None:
    """通过博查 API 采集默认游戏行业热点。"""

    settings = _load_settings_or_exit()
    try:
        collector = SearchHotspotCollector(BochaSearchClient(settings.bocha_settings))
    except ValueError as exc:
        print(f"[red]{exc}[/red]")
        raise typer.Exit(code=1) from exc
    hotspots = collector.collect(list(DEFAULT_GAME_HOTSPOT_QUERIES))
    print(
        {
            "count": len(hotspots),
            "items": [
                {
                    "source": item.source,
                    "title": item.title,
                    "summary": item.summary[:120],
                    "url": str(item.url) if item.url else None,
                    "tags": item.tags,
                }
                for item in hotspots[:10]
            ],
        }
    )
