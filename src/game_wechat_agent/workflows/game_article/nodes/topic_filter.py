"""选题标准化、聚类和可解释评分。"""

from __future__ import annotations

from collections import defaultdict

from game_wechat_agent.agents.registry import build_default_registry
from game_wechat_agent.workflows.common.llm import invoke_agent_json
from game_wechat_agent.workflows.game_article.state import (
    CandidateTopic,
    GameArticleState,
    HotspotRecord,
    TopicScore,
    TopicSelectionDecision,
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
    player_hot_tags = ["玩家讨论", "社区舆论", "争议", "版本更新", "赛事", "热搜"]
    industry_value = 0.85 if any(tag in tag_text for tag in ["出海", "商业化", "Steam"]) else 0.70
    risk_score = 0.35 if any(tag in tag_text for tag in ["社区舆论", "爆料"]) else 0.15
    evidence_availability = min(1.0, 0.4 + record.extraction_confidence * 0.5)
    return TopicScore(
        player_discussion_heat=0.90
        if any(tag in tag_text for tag in player_hot_tags)
        else 0.80
        if record.popularity_signal
        else 0.55,
        industry_value=industry_value,
        account_fit=0.85,
        opinion_potential=0.88 if any(tag in tag_text for tag in player_hot_tags) else 0.75,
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


def select_topic_with_model(state: GameArticleState) -> GameArticleState:
    """让轻量模型从候选热点中自动选择一个写作选题。"""

    if "topic_selection_decision" in state and "selected_topic" in state:
        return {
            "selected_topic": state["selected_topic"],
            "topic_selection_decision": state["topic_selection_decision"],
            "topic_review_status": "approved",
            "topic_review_reason": state["topic_selection_decision"].reason,
        }

    candidates = state.get("candidate_topics", [])
    if not candidates:
        raise ValueError("没有可供自动选择的候选选题")

    if "topic_selection_decision" in state:
        decision = state["topic_selection_decision"]
        selected = _candidate_from_decision(candidates, decision)
        return {
            "selected_topic": selected,
            "topic_review_status": "approved",
            "topic_review_reason": decision.reason,
        }

    agent = build_default_registry().get("topic_selector")
    account_profile = state.get("account_profile")
    output, metadata = invoke_agent_json(
        node_name="select_topic_with_model",
        agent=agent,
        user_payload={
            "game_name": state.get("game_name", ""),
            "account_profile": account_profile.model_dump(mode="json")
            if account_profile
            else None,
            "candidate_topics": [
                {
                    "index": index,
                    "title": candidate.title,
                    "summary": candidate.summary,
                    "score": candidate.score.model_dump(mode="json"),
                    "source_summaries": candidate.source_titles,
                    "tags": candidate.tags,
                }
                for index, candidate in enumerate(candidates)
            ],
            "selection_goal": (
                "选择一个近期、玩家爱看、有冲突感或反常识、"
                "能写成公众号爆点文章的游戏热点。"
            ),
        },
        output_model=TopicSelectionDecision,
    )
    decision = output
    selected = _candidate_from_decision(candidates, decision)
    return {
        "selected_topic": selected,
        "topic_selection_decision": decision,
        "topic_review_status": "approved",
        "topic_review_reason": decision.reason,
        "node_metadata": [*state.get("node_metadata", []), metadata],
    }


def _candidate_from_decision(
    candidates: list[CandidateTopic],
    decision: TopicSelectionDecision,
) -> CandidateTopic:
    """按模型返回的索引解析候选，索引非法时保守回退到最高分候选。"""

    if 0 <= decision.selected_index < len(candidates):
        return candidates[decision.selected_index]
    return candidates[0]
