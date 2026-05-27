"""选题标准化、聚类和可解释评分。"""

from __future__ import annotations

from collections import defaultdict

from game_wechat_agent.workflows.game_article.state import (
    CandidateTopic,
    GameArticleState,
    HotspotRecord,
    TopicScore,
)


def normalize_and_cluster_topics(state: GameArticleState) -> GameArticleState:
    """标准化原始热点，并合并标题完全相同的重复项。"""

    by_title: dict[str, HotspotRecord] = {}
    for record in state.get("raw_hotspots", []):
        key = record.title.strip().lower()
        if key not in by_title:
            by_title[key] = record
    return {"normalized_hotspots": list(by_title.values())}


def score_hotspot(record: HotspotRecord) -> TopicScore:
    """用透明的一阶启发式规则给热点评分。"""

    tag_text = " ".join(record.tags)
    industry_value = 0.85 if any(tag in tag_text for tag in ["出海", "商业化", "Steam"]) else 0.70
    risk_score = 0.35 if any(tag in tag_text for tag in ["社区舆论", "爆料"]) else 0.15
    evidence_availability = min(1.0, 0.4 + record.extraction_confidence * 0.5)
    return TopicScore(
        player_discussion_heat=0.80 if record.popularity_signal else 0.55,
        industry_value=industry_value,
        account_fit=0.85,
        opinion_potential=0.75,
        evidence_availability=evidence_availability,
        timeliness=0.80,
        risk_score=risk_score,
    )


def score_candidate_topics(state: GameArticleState) -> GameArticleState:
    """生成带评分拆解的候选选题排序。"""

    source_titles: dict[str, list[str]] = defaultdict(list)
    candidates: list[CandidateTopic] = []
    for record in state.get("normalized_hotspots", []):
        source_titles[record.title].append(record.source)
        candidates.append(
            CandidateTopic(
                title=record.title,
                summary=record.summary,
                score=score_hotspot(record),
                source_titles=source_titles[record.title],
                tags=record.tags,
            )
        )
    return {"candidate_topics": sorted(candidates, key=lambda item: item.score.total, reverse=True)}
