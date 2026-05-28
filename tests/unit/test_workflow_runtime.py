from __future__ import annotations

import base64

from game_wechat_agent.integrations.image_generation.openai_compatible import ImageGenerationResult
from game_wechat_agent.workflows.game_article.nodes.analysis import should_enrich_ai_game
from game_wechat_agent.workflows.game_article.nodes.images import _persist_image_result
from game_wechat_agent.workflows.game_article.state import (
    CandidateTopic,
    HotspotRecord,
    ImagePlan,
    TopicScore,
)


def test_should_enrich_ai_game_detects_ai_signal() -> None:
    score = TopicScore(
        player_discussion_heat=0.7,
        industry_value=0.8,
        account_fit=0.8,
        opinion_potential=0.8,
        evidence_availability=0.7,
        timeliness=0.8,
        risk_score=0.2,
    )
    state = {
        "selected_topic": CandidateTopic(
            title="AI NPC 工具进入游戏研发流程",
            summary="团队开始测试生成式 NPC。",
            score=score,
            tags=["AI", "研发工具"],
        )
    }

    assert should_enrich_ai_game(state) == "enrich_ai_game_signal"


def test_image_plan_model_keeps_negative_prompt() -> None:
    plan = ImagePlan(cover="封面提示词", inline=["正文图"])

    assert "版权" in plan.negative_prompt


def test_persist_image_result_writes_b64_json(tmp_path) -> None:
    result = ImageGenerationResult(
        raw={"data": [{"b64_json": base64.b64encode(b"image-bytes").decode("ascii")}]}
    )

    output = _persist_image_result(result, tmp_path, "cover.png")

    assert output is not None
    assert output.read_bytes() == b"image-bytes"


def test_hotspot_quality_notes_default_empty() -> None:
    record = HotspotRecord(
        source="manual",
        title="热点",
        summary="摘要",
        observed_at="2026-05-27T00:00:00+00:00",
    )

    assert record.quality_notes == []
