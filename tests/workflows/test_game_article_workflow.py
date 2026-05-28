from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from langgraph.types import Command

from game_wechat_agent.workflows.common.checkpoints import build_memory_checkpointer
from game_wechat_agent.workflows.game_article.graph import build_auto_article_graph, build_graph
from game_wechat_agent.workflows.game_article.nodes import hotspot_collectors
from game_wechat_agent.workflows.game_article.state import (
    AIGameBrief,
    ArticleDraft,
    HotspotRecord,
    ImagePlan,
    ReviewFinding,
    TopicSelectionDecision,
)


class MissingBochaSettings:
    """用于验证缺少博查配置时不生成模拟数据。"""

    @property
    def bocha_settings(self) -> object:
        raise ValueError("缺少博查搜索配置：BOCHA_API_KEY")


def _workflow_inputs(*, ai_topic: bool = False) -> dict[str, Any]:
    """构造不触发真实 LLM 或图片接口的工作流输入。"""

    title = (
        "AI NPC 工具开始进入中小团队游戏制作流程"
        if ai_topic
        else "国产独立游戏进入 Steam 愿望单榜单"
    )
    tags = ["AI", "NPC", "研发工具"] if ai_topic else ["Steam", "独立游戏", "出海"]
    return {
        "raw_hotspots": [
            HotspotRecord(
                source="game-media",
                title=title,
                summary="多个产品在海外平台获得曝光。",
                observed_at="2026-05-27T00:00:00+00:00",
                popularity_signal="wishlist growth",
                extraction_confidence=0.8,
                tags=tags,
            )
        ],
        "analysis_input": "结构化行业分析简报。",
        "ai_game_input": AIGameBrief(
            relevance="high",
            key_signals=["AI NPC", "内容生产流程"],
            product_or_tech_angle="关注 AI 工具进入研发流程后的成本和质量边界。",
            risks=["避免夸大规模化程度。"],
        ),
        "outline_input": ["开场", "事实层", "行业判断", "风险边界"],
        "topic_selection_decision": TopicSelectionDecision(
            selected_index=0,
            reason="测试中自动选择第一个候选。",
            writing_angle="从行业变化角度展开。",
            risk_notes=["需要人工复核来源覆盖。"],
        ),
        "article_output_input": ArticleDraft(
            title_candidates=[f"{title}：游戏行业真正该看的不只是热闹"],
            summary="文章摘要。",
            markdown=f"# {title}\n\n正文。",
            source_mapping=["game-media"],
        ),
        "image_plan_input": ImagePlan(
            cover="游戏行业分析封面图。",
            inline=["信息图：热点、讨论、行业影响。"],
        ),
        "enable_image_generation": False,
        "review_findings_input": [
            ReviewFinding(severity="warning", message="需要人工复核来源覆盖。")
        ],
    }


def _compile_workflow() -> Any:
    """为 interrupt 测试创建带 checkpointer 的图。"""

    return build_graph().compile(checkpointer=build_memory_checkpointer())


def test_workflow_requires_real_hotspot_input(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(hotspot_collectors, "load_settings", lambda: MissingBochaSettings())
    workflow = build_graph().compile()

    with pytest.raises(ValueError, match="BOCHA_API_KEY"):
        workflow.invoke({})


def test_workflow_runs_with_interrupt_resumes() -> None:
    workflow = _compile_workflow()
    config = {"configurable": {"thread_id": "workflow-runs-with-interrupts"}}

    first = workflow.invoke(_workflow_inputs(), config=config)
    assert "__interrupt__" in first
    assert first["__interrupt__"][0].value["type"] == "topic_approval"

    second = workflow.invoke(
        Command(resume={"action": "select", "selected_topic_index": 0}),
        config,
    )
    assert "__interrupt__" in second
    assert second["__interrupt__"][0].value["type"] == "final_review"

    result = workflow.invoke(Command(resume={"decision": "approve"}), config)
    assert result["final_review_status"] == "approved"
    assert result["final_package"].selected_topic == "国产独立游戏进入 Steam 愿望单榜单"
    assert result["final_package"].title_candidates
    assert result["generated_images"] == []


def test_workflow_can_cancel_at_topic_interrupt() -> None:
    workflow = _compile_workflow()
    config = {"configurable": {"thread_id": "workflow-cancel-topic"}}

    first = workflow.invoke(_workflow_inputs(), config=config)
    assert "__interrupt__" in first

    result = workflow.invoke(Command(resume={"action": "cancel", "comment": "来源不足"}), config)
    assert result["topic_review_status"] == "cancelled"
    assert "final_package" not in result


def test_workflow_rejects_invalid_topic_resume() -> None:
    workflow = _compile_workflow()
    config = {"configurable": {"thread_id": "workflow-invalid-topic"}}

    first = workflow.invoke(_workflow_inputs(), config=config)
    assert "__interrupt__" in first

    with pytest.raises(ValueError, match="选题索引超出范围"):
        workflow.invoke(Command(resume={"action": "select", "selected_topic_index": 99}), config)


def test_workflow_records_final_rejection() -> None:
    workflow = _compile_workflow()
    config = {"configurable": {"thread_id": "workflow-final-reject"}}

    first = workflow.invoke(_workflow_inputs(), config=config)
    assert "__interrupt__" in first
    second = workflow.invoke(
        Command(resume={"action": "select", "selected_topic_index": 0}),
        config,
    )
    assert "__interrupt__" in second

    result = workflow.invoke(
        Command(resume={"decision": "reject", "reason": "来源不足"}),
        config,
    )
    assert result["final_review_status"] == "rejected"
    assert result["final_review_reason"] == "来源不足"


def test_workflow_routes_ai_game_enrichment_when_topic_matches() -> None:
    workflow = _compile_workflow()
    config = {"configurable": {"thread_id": "workflow-ai-game-route"}}

    first = workflow.invoke(_workflow_inputs(ai_topic=True), config=config)
    assert "__interrupt__" in first
    second = workflow.invoke(
        Command(resume={"action": "select", "selected_topic_index": 0}),
        config,
    )

    assert "__interrupt__" in second
    snapshot = workflow.get_state(config)
    assert snapshot.values["ai_game_brief"].relevance == "high"


def test_auto_article_workflow_generates_package_without_interrupts() -> None:
    workflow = build_auto_article_graph().compile()
    result = workflow.invoke(_workflow_inputs())

    assert "__interrupt__" not in result
    assert result["topic_review_status"] == "approved"
    assert result["topic_review_reason"] == "测试中自动选择第一个候选。"
    assert result["selected_topic"].title == "国产独立游戏进入 Steam 愿望单榜单"
    assert result["article_output"].markdown.startswith("# 国产独立游戏")
    assert result["article_result"].markdown_draft.startswith("# 国产独立游戏")
    assert result["article_result"].pdf_path
    assert Path(result["article_result"].pdf_path).exists()
    assert "final_package" not in result
