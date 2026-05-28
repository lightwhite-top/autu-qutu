"""风险审核和最终文章包组装节点。"""

from __future__ import annotations

from pydantic import BaseModel, Field

from game_wechat_agent.agents.registry import build_default_registry
from game_wechat_agent.workflows.common.llm import invoke_agent_json
from game_wechat_agent.workflows.game_article.state import (
    ArticlePackage,
    GameArticleState,
    ReviewFinding,
)


def review_article_package(state: GameArticleState) -> GameArticleState:
    """在最终人工确认前审核文章风险。"""

    if "review_findings_input" in state:
        return {"review_findings": state["review_findings_input"]}

    agent = build_default_registry().get("risk_reviewer")
    output, metadata = invoke_agent_json(
        node_name="review_article_package",
        agent=agent,
        user_payload={
            "topic": state["selected_topic"].model_dump(mode="json"),
            "research_note": state["research_note"].model_dump(mode="json"),
            "article_output": state["article_output"].model_dump(mode="json"),
            "image_plan": state["image_plan"].model_dump(mode="json"),
            "generated_images": [
                item.model_dump(mode="json") for item in state.get("generated_images", [])
            ],
        },
        output_model=_ReviewOutput,
    )
    return {
        "review_findings": output.findings,
        "node_metadata": [*state.get("node_metadata", []), metadata],
    }


def build_final_package(state: GameArticleState) -> GameArticleState:
    """组装供人工审核或导出的结构化最终文章包。"""

    topic = state["selected_topic"]
    note = state["research_note"]
    image_plan = state["image_plan"]
    article = state["article_output"]
    blocking = [
        finding.message
        for finding in state.get("review_findings", [])
        if finding.severity == "blocking"
    ]
    package = ArticlePackage(
        selected_topic=topic.title,
        title_candidates=article.title_candidates,
        summary=article.summary,
        markdown_draft=article.markdown,
        cover_image_prompt=image_plan.cover,
        inline_image_prompts=image_plan.inline,
        generated_images=state.get("generated_images", []),
        sources=note.sources,
        review_findings=state.get("review_findings", []),
        unresolved_risks=blocking or ["最终发布前需人工确认来源覆盖是否充分。"],
    )
    return {"final_package": package}


class _ReviewOutput(BaseModel):
    """风险审核节点只需要其中的 findings 字段。"""

    findings: list[ReviewFinding] = Field(default_factory=list)
