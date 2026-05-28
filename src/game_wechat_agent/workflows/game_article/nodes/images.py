"""图片提示词规划节点。"""

from __future__ import annotations

import base64
import logging
import time
from pathlib import Path
from uuid import uuid4

import httpx

from game_wechat_agent.agents.registry import build_default_registry
from game_wechat_agent.config.settings import load_settings
from game_wechat_agent.integrations.image_generation.openai_compatible import (
    ImageGenerationResult,
    OpenAICompatibleImageClient,
)
from game_wechat_agent.workflows.common.llm import invoke_agent_json
from game_wechat_agent.workflows.game_article.state import (
    GameArticleState,
    GeneratedImageAsset,
    ImagePlan,
)

logger = logging.getLogger(__name__)


def generate_image_plan(state: GameArticleState) -> GameArticleState:
    """通过视觉规划 Agent 生成封面和文中配图提示词。"""

    if "image_plan_input" in state:
        return {"image_plan": state["image_plan_input"]}

    agent = build_default_registry().get("visual_director")
    plan, metadata = invoke_agent_json(
        node_name="generate_image_plan",
        agent=agent,
        user_payload={
            "game_name": state.get("game_name", ""),
            "topic": state["selected_topic"].model_dump(mode="json"),
            "article_output": state["article_output"].model_dump(mode="json"),
            "image_requirements": {
                "cover_size": "1536x1024",
                "inline_count": 2,
                "inline_sizes": ["1024x1536", "1536x1024"],
                "must_include_game_name": True,
                "style": "贴近玩家熟悉的游戏氛围、角色观感、武器装备、地图环境、UI氛围和热点场景。",
                "usage": "图片会直接嵌入公众号发布版正文中，不输出到文章尾部。",
            },
            "visual_constraints": [
                "不要泛化成和游戏无关的科技背景",
                "不要输出低清晰度或主体混乱的画面",
            ],
        },
        output_model=ImagePlan,
    )
    plan = _normalize_image_plan(plan, state.get("game_name", ""))
    return {
        "image_plan": plan,
        "node_metadata": [*state.get("node_metadata", []), metadata],
    }


def generate_image_assets(state: GameArticleState) -> GameArticleState:
    """按运行开关真实生成图片，并把轻量元数据写入状态。"""

    if not state.get("enable_image_generation", False):
        logger.info("图片生成已关闭，跳过真实图片接口调用")
        return {"generated_images": []}

    settings = load_settings()
    client = OpenAICompatibleImageClient(settings.image_settings, timeout_seconds=300)
    plan = _normalize_image_plan(state["image_plan"], state.get("game_name", ""))
    prompts = [
        ("cover", plan.cover, plan.cover_size),
        *[
            ("inline", prompt, _inline_size_for_index(plan.inline_sizes, index))
            for index, prompt in enumerate(plan.inline)
        ],
    ]
    assets: list[GeneratedImageAsset] = []
    output_dir = Path("outputs") / "game_article" / "images" / uuid4().hex
    for index, (role, prompt, size) in enumerate(prompts):
        result = _generate_image_with_retry(
            client=client,
            index=index,
            role=role,
            prompt=prompt,
            size=size,
        )
        if result is None:
            continue
        output_path = _persist_image_result(result, output_dir, f"{role}-{index}.png")
        logger.info(
            "图片生成完成：index=%s role=%s size=%s output_path=%s",
            index,
            role,
            size,
            output_path,
        )
        assets.append(
            GeneratedImageAsset(
                role="cover" if role == "cover" else "inline",
                prompt=prompt,
                size=size,
                provider=str(settings.image_settings.provider),
                model=str(settings.image_settings.model),
                output_path=str(output_path) if output_path else None,
                response_keys=sorted(result.raw.keys()),
            )
        )
    return {"generated_images": assets}


def _generate_image_with_retry(
    *,
    client: OpenAICompatibleImageClient,
    index: int,
    role: str,
    prompt: str,
    size: str,
    max_attempts: int = 2,
) -> ImageGenerationResult | None:
    """生成单张图片；网络断连时简洁记录并重试一次。"""

    for attempt in range(1, max_attempts + 1):
        logger.info(
            "图片生成开始：index=%s role=%s size=%s attempt=%s/%s prompt=%s",
            index,
            role,
            size,
            attempt,
            max_attempts,
            prompt[:120],
        )
        try:
            return client.generate(prompt, size=size)
        except httpx.HTTPStatusError as exc:
            logger.warning(
                "图片生成 HTTP 失败：index=%s role=%s attempt=%s/%s status=%s body=%s",
                index,
                role,
                attempt,
                max_attempts,
                exc.response.status_code,
                exc.response.text[:300],
            )
        except httpx.HTTPError as exc:
            logger.warning(
                "图片生成请求失败：index=%s role=%s attempt=%s/%s error_type=%s message=%s",
                index,
                role,
                attempt,
                max_attempts,
                type(exc).__name__,
                str(exc),
            )
            logger.debug("图片生成请求异常堆栈", exc_info=exc)
        if attempt < max_attempts:
            logger.info(
                "图片生成准备重试：index=%s role=%s next_attempt=%s",
                index,
                role,
                attempt + 1,
            )
            time.sleep(2)

    logger.error("图片生成最终失败，已跳过：index=%s role=%s size=%s", index, role, size)
    return None


def _normalize_image_plan(plan: ImagePlan, game_name: str) -> ImagePlan:
    """收紧视觉计划，保证提示词围绕当前游戏且图片数量适合自动发布。"""

    normalized_game_name = game_name.strip()
    inline_prompts = list(plan.inline[:2])
    if not inline_prompts:
        inline_prompts = [
            "正文配图，适合插入开头冲突之后，使用原创信息图表达玩家关注点和事件爆点。",
            "正文配图，适合插入中段分析之前，使用原创对比图解释版本变化和玩家反馈。",
        ]

    return plan.model_copy(
        update={
            "cover": _ensure_game_name(plan.cover, normalized_game_name),
            "inline": [
                _ensure_game_name(prompt, normalized_game_name)
                for prompt in inline_prompts
            ],
            "cover_size": _valid_image_size(plan.cover_size, fallback="1536x1024"),
            "inline_sizes": _normalize_inline_sizes(plan.inline_sizes, len(inline_prompts)),
        }
    )


def _ensure_game_name(prompt: str, game_name: str) -> str:
    """确保图片提示词携带游戏名，让图像模型围绕当前游戏生成。"""

    if not game_name or game_name in prompt:
        return prompt
    return f"围绕《{game_name}》这款游戏的公众号文章配图，{prompt}"


def _normalize_inline_sizes(sizes: list[str], count: int) -> list[str]:
    """为正文配图分配不同画幅，避免所有图片都是同一尺寸。"""

    defaults = ["1024x1536", "1536x1024", "1024x1024"]
    normalized = [
        _valid_image_size(size, fallback=defaults[index % len(defaults)])
        for index, size in enumerate(sizes[:count])
    ]
    while len(normalized) < count:
        normalized.append(defaults[len(normalized) % len(defaults)])
    if len(set(normalized)) == 1 and len(normalized) > 1:
        normalized[1] = "1536x1024" if normalized[0] != "1536x1024" else "1024x1536"
    return normalized


def _inline_size_for_index(sizes: list[str], index: int) -> str:
    """按正文图索引返回请求尺寸，缺省时使用竖图和横图交替。"""

    if index < len(sizes):
        return sizes[index]
    return ["1024x1536", "1536x1024", "1024x1024"][index % 3]


def _valid_image_size(size: str, *, fallback: str) -> str:
    """过滤图片接口常见尺寸，避免模型输出不可用规格导致请求失败。"""

    allowed = {"1024x1024", "1024x1536", "1536x1024"}
    return size if size in allowed else fallback


def _persist_image_result(
    result: ImageGenerationResult,
    output_dir: Path,
    filename: str,
) -> Path | None:
    """把图片接口返回的首张图落到被 Git 忽略的运行时目录。"""

    data = result.raw.get("data")
    if not isinstance(data, list) or not data or not isinstance(data[0], dict):
        return None

    image_bytes = _image_bytes_from_item(data[0])
    if image_bytes is None:
        return None

    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / filename
    output_path.write_bytes(image_bytes)
    return output_path


def _image_bytes_from_item(item: dict[object, object]) -> bytes | None:
    """兼容 `b64_json` 和 `url` 两类 OpenAI 风格图片响应。"""

    b64_json = item.get("b64_json")
    if isinstance(b64_json, str) and b64_json.strip():
        return base64.b64decode(b64_json)

    url = item.get("url")
    if isinstance(url, str) and url.strip():
        with httpx.Client(timeout=120) as client:
            response = client.get(url)
            response.raise_for_status()
        return response.content
    return None
