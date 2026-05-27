"""按任务拆分的模型配置解析。"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, Field, model_validator


class ModelProfileName(StrEnum):
    """工作流节点使用的模型配置名称。"""

    SCREENING = "screening"
    REASONING = "reasoning"
    WRITING = "writing"
    REVIEW = "review"
    IMAGE_PROMPTING = "image_prompting"


class ModelProfiles(BaseModel):
    """按工作流任务类型分组的模型名称。"""

    screening: str = Field(min_length=1)
    reasoning: str = Field(min_length=1)
    writing: str = Field(min_length=1)
    review: str = Field(min_length=1)
    image_prompting: str = Field(min_length=1)

    @classmethod
    def from_optional_values(
        cls,
        *,
        screening: str | None,
        reasoning: str | None,
        writing: str | None,
        review: str | None,
        image_prompting: str | None,
    ) -> ModelProfiles:
        """用推理模型作为共享兜底值来构造配置。

        团队还没有拆分成本和能力分层时，推理模型通常是筛选、写作、
        审核和图片提示词任务最稳妥的默认选择。
        """

        fallback = reasoning or screening or writing or review or image_prompting
        if not fallback:
            raise ValueError(
                "至少需要配置一个大模型名称；请设置 LLM_REASONING_MODEL 或其他 "
                "LLM_*_MODEL 变量。"
            )
        return cls(
            screening=screening or fallback,
            reasoning=reasoning or fallback,
            writing=writing or fallback,
            review=review or fallback,
            image_prompting=image_prompting or fallback,
        )

    @model_validator(mode="after")
    def ensure_non_blank_values(self) -> ModelProfiles:
        """拒绝只包含空白字符的模型名称。"""

        for field_name in type(self).model_fields:
            value = getattr(self, field_name)
            if not value.strip():
                raise ValueError(f"模型配置 {field_name} 不能为空")
        return self

    def get(self, profile: ModelProfileName) -> str:
        """返回指定任务配置对应的模型名称。"""

        values = {
            ModelProfileName.SCREENING: self.screening,
            ModelProfileName.REASONING: self.reasoning,
            ModelProfileName.WRITING: self.writing,
            ModelProfileName.REVIEW: self.review,
            ModelProfileName.IMAGE_PROMPTING: self.image_prompting,
        }
        return values[profile]
