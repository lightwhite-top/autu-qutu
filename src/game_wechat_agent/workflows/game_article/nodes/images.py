"""图片提示词规划节点。"""

from __future__ import annotations

import base64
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


def generate_image_plan(state: GameArticleState) -> GameArticleState:
    """通过视觉规划 Agent 生成封面和文中配图提示词。"""

    if "image_plan_input" in state:
        return {"image_plan": state["image_plan_input"]}

    agent = build_default_registry().get("visual_director")
    plan, metadata = invoke_agent_json(
        node_name="generate_image_plan",
        agent=agent,
        user_payload={
            "topic": state["selected_topic"].model_dump(mode="json"),
            "article_output": state["article_output"].model_dump(mode="json"),
            "review_constraints": [
                "不要出现具体厂商 LOGO",
                "不要复制受版权保护角色、官方截图、真人肖像或特定在世艺术家风格",
            ],
        },
        output_model=ImagePlan,
    )
    return {
        "image_plan": plan,
        "node_metadata": [*state.get("node_metadata", []), metadata],
    }


def generate_image_assets(state: GameArticleState) -> GameArticleState:
    """按运行开关真实生成图片，并把轻量元数据写入状态。"""

    if not state.get("enable_image_generation", False):
        return {"generated_images": []}

    settings = load_settings()
    client = OpenAICompatibleImageClient(settings.image_settings)
    plan = state["image_plan"]
    prompts = [("cover", plan.cover), *[("inline", prompt) for prompt in plan.inline]]
    assets: list[GeneratedImageAsset] = []
    output_dir = Path("outputs") / "game_article" / "images" / uuid4().hex
    for index, (role, prompt) in enumerate(prompts):
        result = client.generate(prompt)
        output_path = _persist_image_result(result, output_dir, f"{role}-{index}.png")
        assets.append(
            GeneratedImageAsset(
                role="cover" if role == "cover" else "inline",
                prompt=prompt,
                provider=str(settings.image_settings.provider),
                model=str(settings.image_settings.model),
                output_path=str(output_path) if output_path else None,
                response_keys=sorted(result.raw.keys()),
            )
        )
    return {"generated_images": assets}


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
