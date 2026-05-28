"""工作流共享状态模型。"""

from __future__ import annotations

from datetime import UTC, datetime

from pydantic import BaseModel, Field, HttpUrl


def utc_now_iso() -> str:
    """返回当前 UTC 时间的 ISO-8601 字符串。"""

    return datetime.now(UTC).isoformat()


class SourceReference(BaseModel):
    """搜索或研究过程中捕获的来源。"""

    title: str
    url: HttpUrl | None = None
    source: str
    captured_at: str = Field(default_factory=utc_now_iso)
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)


class HumanReviewRequest(BaseModel):
    """人工审核暂停点使用的可序列化载荷。"""

    review_type: str
    title: str
    summary: str
    options: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)


class NodeExecutionMetadata(BaseModel):
    """记录节点执行所用 profile 和输出形态，便于 Studio 调试。"""

    node: str
    agent: str | None = None
    model_profile: str | None = None
    output_schema: str | None = None
    external_call: bool = False
