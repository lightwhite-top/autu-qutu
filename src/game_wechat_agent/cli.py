"""命令行入口。"""

from __future__ import annotations

import logging
from typing import Any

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
from game_wechat_agent.workflows.game_article.graph import auto_article_graph

app = typer.Typer(help="游戏行业微信公众号文章工作流工具。")
logger = logging.getLogger(__name__)


_WORKFLOW_STAGE_DESCRIPTIONS: dict[str, tuple[str, str]] = {
    "load_account_profile": (
        "加载账号定位",
        "读取默认公众号定位，用来决定选题偏好和文章语气。",
    ),
    "plan_game_hotspot_queries": (
        "生成搜索关键词",
        "轻量模型根据游戏名拆出多条近期热点搜索词，覆盖玩家讨论、版本、赛事、争议等角度。",
    ),
    "collect_game_hotspots": (
        "并行采集热点",
        "调用博查搜索逐条查询关键词，把网页结果整理成候选热点。",
    ),
    "normalize_and_cluster_topics": (
        "整理搜索结果",
        "去掉重复标题，把搜索结果标准化成后续可评分的热点记录。",
    ),
    "score_candidate_topics": (
        "候选选题打分",
        "按玩家讨论度、爆点潜力、时效性和证据充分度给热点排序。",
    ),
    "select_topic_with_model": (
        "自动选择选题",
        "让模型从候选热点中挑一个最适合写成玩家爱看公众号文章的切入点。",
    ),
    "research_selected_topic": (
        "整理选题资料",
        "把选中热点背后的关键事实、来源和待展开问题整理给写作链路。",
    ),
    "route_analysis_depth": (
        "判断分析深度",
        "根据选题复杂度决定走快速分析还是更深的行业分析。",
    ),
    "build_analysis_brief": (
        "生成分析简报",
        "模型把资料转成文章观点、冲突点、反方视角和可写结构。",
    ),
    "enrich_ai_game_signal": (
        "补充 AI 游戏信号",
        "只有选题涉及 AI/技术变化时触发，用来补充技术和产业角度。",
    ),
    "plan_article_outline": (
        "规划文章大纲",
        "根据选题和分析简报生成文章结构，决定开头爆点和段落顺序。",
    ),
    "write_article_draft": (
        "撰写发布正文",
        "写作模型生成可直接发布的公众号正文，并清理内部建议和风险栏目。",
    ),
    "generate_image_plan": (
        "规划配图方案",
        "根据文章内容生成封面和正文配图提示词，并决定横图/竖图尺寸。",
    ),
    "generate_image_assets": (
        "生成真实配图",
        "调用图片模型逐张生成图片，成功的图片会保存到 outputs 目录。",
    ),
    "export_article_pdf": (
        "导出文章 PDF",
        "把发布正文和已生成配图嵌入排版，生成最终 PDF 文件。",
    ),
    "build_article_result": (
        "汇总最终结果",
        "汇总标题、正文、图片路径和 PDF 路径，作为命令最终输出。",
    ),
}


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


def _validate_draft_article_config_or_exit(settings: AppSettings) -> None:
    """校验游戏名文章生成链路需要的外部服务配置。"""

    missing = []
    if not settings.bocha_configured:
        missing.append("BOCHA_API_KEY")
    missing.extend(settings.missing_llm_credentials)
    if missing:
        print("[red]文章生成配置不完整，无法继续。[/red]")
        print(f"缺少：{', '.join(missing)}")
        print("请在本地 .env 中补齐上述变量后重试。")
        raise typer.Exit(code=1)


def _configure_logging(verbose: bool) -> None:
    """配置命令行日志，默认展示关键流程，verbose 展示更细调试信息。"""

    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s - %(message)s",
        datefmt="%H:%M:%S",
        force=True,
    )
    if not verbose:
        logging.getLogger("httpx").setLevel(logging.WARNING)
        logging.getLogger("httpcore").setLevel(logging.WARNING)


def _log_workflow_update(node_name: str, payload: dict[str, Any]) -> None:
    """把 LangGraph 节点更新转换成面向使用者的进度日志。"""

    stage_name, description = _WORKFLOW_STAGE_DESCRIPTIONS.get(
        node_name,
        (node_name, "执行工作流节点。"),
    )
    print(f"[cyan]▶ {stage_name}[/cyan] [dim]({node_name})[/dim]")
    print(f"  {description}")
    if "hotspot_queries" in payload:
        print({"搜索词": payload["hotspot_queries"]})
    if "raw_hotspots" in payload:
        print({"热点数量": len(payload["raw_hotspots"])})
    if "candidate_topics" in payload:
        print({"候选选题数量": len(payload["candidate_topics"])})
    if "selected_topic" in payload:
        print({"选中选题": payload["selected_topic"].title})
    if "article_output" in payload:
        article = payload["article_output"]
        title = article.title_candidates[0] if article.title_candidates else ""
        print({"文章标题": title, "正文预览": article.markdown[:160]})
    if "image_plan" in payload:
        plan = payload["image_plan"]
        print(
            {
                "图片计划": {
                    "cover_size": plan.cover_size,
                    "inline_count": len(plan.inline),
                    "inline_sizes": plan.inline_sizes,
                }
            }
        )
    if "generated_images" in payload:
        print(
            {
                "生成图片": [
                    {
                        "role": item.role,
                        "size": item.size,
                        "output_path": item.output_path,
                    }
                    for item in payload["generated_images"]
                ]
            }
        )
    if "pdf_path" in payload:
        print({"PDF": payload["pdf_path"]})
    if "article_result" in payload:
        result = payload["article_result"]
        print(
            {
                "完成": {
                    "title": result.title_candidates[0]
                    if result.title_candidates
                    else result.selected_topic,
                    "pdf_path": result.pdf_path,
                    "image_count": len(result.generated_images),
                }
            }
        )


@app.command()
def check_config() -> None:
    """校验运行时配置，但不调用外部供应商。"""

    settings = _load_settings_or_exit()
    print(
        {
            "llm_provider": settings.llm_provider,
            "api_base": str(settings.llm_api_base) if settings.llm_api_base else None,
            "missing_llm_credentials": settings.missing_llm_credentials,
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


@app.command()
def draft_game_article(
    game_name: str = typer.Argument(..., help="要追踪热点并生成文章的游戏名。"),
    generate_images: bool = typer.Option(True, help="是否真实调用图片生成接口。"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="打印节点内部调试日志。"),
) -> None:
    """输入游戏名，搜索近期热点并自动生成文章、配图和 PDF。"""

    _configure_logging(verbose)
    _validate_draft_article_config_or_exit(_load_settings_or_exit())
    print(f"[green]开始生成游戏文章：{game_name}[/green]")
    try:
        result: dict[str, Any] = {}
        for update in auto_article_graph.stream(
            {
                "game_name": game_name,
                # 默认生成真实配图和 PDF，让命令产物接近可发布状态。
                "enable_image_generation": generate_images,
            },
            stream_mode="updates",
        ):
            for node_name, payload in update.items():
                result.update(payload)
                _log_workflow_update(node_name, payload)
    except httpx.ReadTimeout as exc:
        print("[red]外部模型接口响应超时，文章生成未完成。[/red]")
        print("可以调高 .env 中的 LLM_TIMEOUT_SECONDS，或稍后重试。")
        raise typer.Exit(code=1) from exc
    except httpx.HTTPStatusError as exc:
        print(f"[red]外部接口返回 HTTP 错误：{exc.response.status_code}[/red]")
        print(exc.response.text[:1000])
        raise typer.Exit(code=1) from exc
    except Exception:
        logger.exception("文章生成流程异常")
        print("[red]文章生成流程异常，详情见上方日志。[/red]")
        raise

    if "article_result" not in result:
        print("[red]文章生成未产出最终结果。[/red]")
        raise typer.Exit(code=1)

    article_result = result["article_result"]
    print("[green]文章生成完成[/green]")
    print(
        {
            "game_name": game_name,
            "recommended_title": article_result.title_candidates[0]
            if article_result.title_candidates
            else article_result.selected_topic,
            "summary": article_result.summary,
            "publish_markdown": article_result.markdown_draft,
            "generated_images": [
                {
                    "role": item.role,
                    "size": item.size,
                    "output_path": item.output_path,
                }
                for item in article_result.generated_images
            ],
            "pdf_path": article_result.pdf_path,
        }
    )
