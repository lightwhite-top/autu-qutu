"""游戏文章工作流的类型化状态。"""

from __future__ import annotations

from typing import Literal, TypedDict

from pydantic import BaseModel, Field, HttpUrl

from game_wechat_agent.workflows.common.state import SourceReference


class AccountProfile(BaseModel):
    """用于指导选题匹配和写作风格的公众号定位。"""

    name: str = "游戏行业观察"
    audience: str = "关注游戏产品、公司、商业化和行业趋势的从业者"
    style: str = "克制、清晰、有观点，避免标题党和未经证实的爆料"
    focus_tags: list[str] = Field(default_factory=lambda: ["游戏行业", "产品分析", "商业化"])


class HotspotRecord(BaseModel):
    """来源采集器返回的标准化候选热点记录。"""

    source: str
    title: str
    summary: str
    url: HttpUrl | None = None
    observed_at: str
    popularity_signal: str | None = None
    extraction_confidence: float = Field(default=0.5, ge=0.0, le=1.0)
    tags: list[str] = Field(default_factory=list)


class TopicScore(BaseModel):
    """游戏行业选题的可解释评分维度。"""

    player_discussion_heat: float = Field(ge=0.0, le=1.0)
    industry_value: float = Field(ge=0.0, le=1.0)
    account_fit: float = Field(ge=0.0, le=1.0)
    opinion_potential: float = Field(ge=0.0, le=1.0)
    evidence_availability: float = Field(ge=0.0, le=1.0)
    timeliness: float = Field(ge=0.0, le=1.0)
    risk_score: float = Field(ge=0.0, le=1.0)

    @property
    def total(self) -> float:
        """返回用于候选排序的加权选题分。"""

        return (
            self.player_discussion_heat * 0.20
            + self.industry_value * 0.20
            + self.account_fit * 0.20
            + self.opinion_potential * 0.15
            + self.evidence_availability * 0.10
            + self.timeliness * 0.10
            - self.risk_score * 0.05
        )


class CandidateTopic(BaseModel):
    """带证据和评分拆解的候选选题。"""

    title: str
    summary: str
    score: TopicScore
    source_titles: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)


class ResearchNote(BaseModel):
    """传给大纲和写作节点的研究材料。"""

    topic_title: str
    key_facts: list[str]
    sources: list[SourceReference]
    open_questions: list[str] = Field(default_factory=list)


class ArticlePackage(BaseModel):
    """发布或导出前供人工审核的最终文章包。"""

    selected_topic: str
    title_candidates: list[str]
    summary: str
    markdown_draft: str
    cover_image_prompt: str
    inline_image_prompts: list[str]
    sources: list[SourceReference]
    review_findings: list[str]
    unresolved_risks: list[str]


class GameArticleState(TypedDict, total=False):
    """游戏文章工作流节点共享的 LangGraph 状态。"""

    account_profile: AccountProfile
    raw_hotspots: list[HotspotRecord]
    normalized_hotspots: list[HotspotRecord]
    candidate_topics: list[CandidateTopic]
    selected_topic: CandidateTopic
    topic_review_status: Literal["pending", "approved", "cancelled"]
    research_note: ResearchNote
    analysis_depth: Literal["quick", "deep"]
    analysis_brief: str
    outline: list[str]
    article_draft: str
    image_plan: dict[str, list[str] | str]
    review_findings: list[str]
    final_package: ArticlePackage
    final_review_status: Literal["pending", "approved", "rejected"]
