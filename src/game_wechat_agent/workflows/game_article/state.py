"""游戏文章工作流的类型化状态。"""

from __future__ import annotations

from typing import Literal, TypedDict

from pydantic import AliasChoices, BaseModel, Field, HttpUrl

from game_wechat_agent.workflows.common.state import NodeExecutionMetadata, SourceReference


class AccountProfile(BaseModel):
    """用于指导选题匹配和写作风格的公众号定位。"""

    name: str = "游戏热点观察"
    audience: str = "关注热门游戏动态、版本变化、玩家讨论和行业趋势的玩家与从业者"
    style: str = "玩家视角、开头有爆点、表达直接，有事实边界但不写成资料汇编"
    focus_tags: list[str] = Field(
        default_factory=lambda: ["游戏热点", "玩家讨论", "版本更新", "产品分析"]
    )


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
    quality_notes: list[str] = Field(default_factory=list)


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


class PlannedSearchQuery(BaseModel):
    """轻量模型为单游戏热点搜索规划的结构化查询。"""

    query: str
    source: str
    tags: list[str] = Field(default_factory=list)


class TopicSelectionDecision(BaseModel):
    """自动选题模型返回的可解释选择结果。"""

    selected_index: int
    reason: str
    writing_angle: str = ""
    risk_notes: list[str] = Field(default_factory=list)


class ResearchNote(BaseModel):
    """传给大纲和写作节点的研究材料。"""

    topic_title: str
    key_facts: list[str]
    sources: list[SourceReference]
    open_questions: list[str] = Field(default_factory=list)


class AIGameBrief(BaseModel):
    """AI 与游戏交叉选题的补充研究简报。"""

    relevance: Literal["none", "low", "medium", "high"]
    key_signals: list[str] = Field(default_factory=list)
    product_or_tech_angle: str = ""
    risks: list[str] = Field(default_factory=list)


class ArticleDraft(BaseModel):
    """写作 Agent 返回的结构化文章草稿。"""

    title_candidates: list[str] = Field(default_factory=list)
    summary: str
    markdown: str
    source_mapping: list[str] = Field(default_factory=list)


class ImagePlan(BaseModel):
    """视觉规划 Agent 返回的图片提示词方案。"""

    cover: str
    inline: list[str] = Field(default_factory=list)
    cover_size: str = "1536x1024"
    inline_sizes: list[str] = Field(default_factory=lambda: ["1024x1536", "1536x1024"])
    negative_prompt: str = "避免低清晰度、主体混乱、文字乱码、比例严重变形、过曝或过暗。"
    prompt_source: str = "VisualDirector"


class GeneratedImageAsset(BaseModel):
    """真实图片生成结果在工作流状态中的轻量元数据。"""

    role: Literal["cover", "inline"]
    prompt: str
    size: str = "1024x1024"
    provider: str
    model: str
    output_path: str | None = None
    response_keys: list[str] = Field(default_factory=list)


class ReviewFinding(BaseModel):
    """风险审核 Agent 输出的结构化单条发现。"""

    severity: Literal["blocking", "warning", "suggestion"]
    message: str
    field: str | None = None


class TopicSelectionResume(BaseModel):
    """选题审核 interrupt 恢复时允许的输入结构。"""

    action: Literal["select", "cancel"]
    selected_index: int | None = Field(
        default=None,
        validation_alias=AliasChoices("selected_index", "selected_topic_index"),
    )
    selected_title: str | None = Field(
        default=None,
        validation_alias=AliasChoices("selected_title", "selected_topic_title"),
    )
    reason: str | None = Field(default=None, validation_alias=AliasChoices("reason", "comment"))


class FinalReviewResume(BaseModel):
    """最终审核 interrupt 恢复时允许的输入结构。"""

    action: Literal["approve", "reject"] = Field(
        validation_alias=AliasChoices("action", "decision")
    )
    reason: str | None = None


class ArticlePackage(BaseModel):
    """发布或导出前供人工审核的最终文章包。"""

    selected_topic: str
    title_candidates: list[str]
    summary: str
    markdown_draft: str
    cover_image_prompt: str
    inline_image_prompts: list[str]
    generated_images: list[GeneratedImageAsset] = Field(default_factory=list)
    sources: list[SourceReference]
    review_findings: list[ReviewFinding]
    unresolved_risks: list[str]


class ArticleResult(BaseModel):
    """自动文章图结束时直接展示给用户的草稿结果。"""

    selected_topic: str
    title_candidates: list[str]
    summary: str
    markdown_draft: str
    cover_image_prompt: str
    inline_image_prompts: list[str]
    generated_images: list[GeneratedImageAsset] = Field(default_factory=list)
    sources: list[SourceReference]
    pdf_path: str | None = None


class GameArticleState(TypedDict, total=False):
    """游戏文章工作流节点共享的 LangGraph 状态。"""

    game_name: str
    account_profile: AccountProfile
    planned_search_queries: list[PlannedSearchQuery]
    hotspot_queries: list[str]
    raw_hotspots: list[HotspotRecord]
    normalized_hotspots: list[HotspotRecord]
    candidate_topics: list[CandidateTopic]
    selected_topic: CandidateTopic
    topic_selection_decision: TopicSelectionDecision
    topic_review_status: Literal["pending", "approved", "cancelled"]
    topic_review_reason: str
    research_note: ResearchNote
    analysis_depth: Literal["quick", "deep"]
    analysis_input: str
    analysis_brief: str
    ai_game_input: AIGameBrief
    ai_game_brief: AIGameBrief
    outline_input: list[str]
    outline: list[str]
    article_output_input: ArticleDraft
    article_output: ArticleDraft
    article_draft: str
    image_plan_input: ImagePlan
    image_plan: ImagePlan
    enable_image_generation: bool
    generated_images: list[GeneratedImageAsset]
    pdf_path: str
    review_findings_input: list[ReviewFinding]
    review_findings: list[ReviewFinding]
    article_result: ArticleResult
    final_package: ArticlePackage
    final_review_status: Literal["pending", "approved", "rejected"]
    final_review_reason: str
    node_metadata: list[NodeExecutionMetadata]
