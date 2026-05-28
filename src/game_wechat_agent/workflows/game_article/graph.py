"""游戏行业微信公众号文章工作流的 LangGraph 骨架。"""

from __future__ import annotations

from collections.abc import Sequence

from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from game_wechat_agent.workflows.game_article.nodes.analysis import (
    build_analysis_brief,
    enrich_ai_game_signal,
    plan_article_outline,
    route_analysis_depth,
    should_enrich_ai_game,
)
from game_wechat_agent.workflows.game_article.nodes.hotspot_collectors import (
    collect_game_hotspots,
    plan_game_hotspot_queries,
)
from game_wechat_agent.workflows.game_article.nodes.images import (
    generate_image_assets,
    generate_image_plan,
)
from game_wechat_agent.workflows.game_article.nodes.pdf import export_article_pdf
from game_wechat_agent.workflows.game_article.nodes.research import research_selected_topic
from game_wechat_agent.workflows.game_article.nodes.result import build_article_result
from game_wechat_agent.workflows.game_article.nodes.review import (
    build_final_package,
    review_article_package,
)
from game_wechat_agent.workflows.game_article.nodes.topic_filter import (
    normalize_and_cluster_topics,
    score_candidate_topics,
    select_topic_with_model,
)
from game_wechat_agent.workflows.game_article.nodes.writer import write_article_draft
from game_wechat_agent.workflows.game_article.state import (
    AccountProfile,
    CandidateTopic,
    FinalReviewResume,
    GameArticleState,
    TopicSelectionResume,
)


def load_account_profile(state: GameArticleState) -> GameArticleState:
    """没有外部传入公众号定位时加载默认定位。"""

    if "account_profile" in state:
        return {}
    return {"account_profile": AccountProfile()}


def human_select_topic(state: GameArticleState) -> GameArticleState:
    """选题确认节点，通过 LangGraph interrupt 等待人工选择。"""

    candidates = state.get("candidate_topics", [])
    if not candidates:
        raise ValueError("没有可供人工选择的候选选题")
    payload = {
        "type": "topic_approval",
        "message": "请选择一个候选选题，或取消本次运行。",
        "candidates": [
            {
                "index": index,
                "title": candidate.title,
                "summary": candidate.summary,
                "score": candidate.score.model_dump(mode="json"),
                "source_summaries": candidate.source_titles,
                "risk_hints": [
                    f"risk_score={candidate.score.risk_score:.2f}",
                    *[
                        note
                        for note in candidate.tags
                        if note.startswith("quality:downgraded:")
                    ],
                ],
            }
            for index, candidate in enumerate(candidates)
        ],
        "resume_schema": {
            "action": "select | cancel",
            "selected_topic_index": "number, action=select 时必填",
            "selected_topic_title": "string, 可选",
            "comment": "string, 可选",
        },
    }
    resume = TopicSelectionResume.model_validate(interrupt(payload))
    if resume.action == "cancel":
        return {
            "topic_review_status": "cancelled",
            "topic_review_reason": resume.reason or "人工取消选题",
        }

    selected = _resolve_selected_topic(candidates, resume)
    return {
        "selected_topic": selected,
        "topic_review_status": "approved",
        "topic_review_reason": resume.reason or "",
    }


def auto_select_top_topic(state: GameArticleState) -> GameArticleState:
    """自动选择评分最高的候选选题，用于游戏名直出文章的简化流程。"""

    candidates = state.get("candidate_topics", [])
    if not candidates:
        raise ValueError("没有可供自动选择的候选选题")
    selected = candidates[0]
    return {
        "selected_topic": selected,
        "topic_review_status": "approved",
        "topic_review_reason": "自动选择评分最高的近期热点",
    }


def human_final_review(state: GameArticleState) -> GameArticleState:
    """最终人工审核节点，通过 LangGraph interrupt 等待批准或驳回。"""

    if "final_package" not in state:
        raise ValueError("没有可供审核的最终文章包")
    payload = {
        "type": "final_review",
        "message": "请审核最终文章包。只有 approve 会允许进入发布导向流程。",
        "final_package": state["final_package"].model_dump(mode="json"),
        "resume_schema": {
            "decision": "approve | reject",
            "reason": "string, reject 时必填",
        },
    }
    resume = FinalReviewResume.model_validate(interrupt(payload))
    if resume.action == "reject":
        return {
            "final_review_status": "rejected",
            "final_review_reason": resume.reason or "人工驳回最终文章包",
        }
    return {
        "final_review_status": "approved",
        "final_review_reason": resume.reason or "",
    }


def stop_if_topic_cancelled(state: GameArticleState) -> str:
    """选题被取消时终止图，避免继续调用模型或生成内容。"""

    return END if state.get("topic_review_status") == "cancelled" else "research_selected_topic"


def build_graph() -> StateGraph[GameArticleState]:
    """构造显式 LangGraph 工作流。

    这里返回未编译的图，调用方可以按环境选择内存或持久化 checkpointer。
    """

    graph = StateGraph(GameArticleState)
    graph.add_node("load_account_profile", load_account_profile)
    graph.add_node("collect_game_hotspots", collect_game_hotspots)
    graph.add_node("normalize_and_cluster_topics", normalize_and_cluster_topics)
    graph.add_node("score_candidate_topics", score_candidate_topics)
    graph.add_node("human_select_topic", human_select_topic)
    graph.add_node("research_selected_topic", research_selected_topic)
    graph.add_node("route_analysis_depth", route_analysis_depth)
    graph.add_node("build_analysis_brief", build_analysis_brief)
    graph.add_node("enrich_ai_game_signal", enrich_ai_game_signal)
    graph.add_node("plan_article_outline", plan_article_outline)
    graph.add_node("write_article_draft", write_article_draft)
    graph.add_node("generate_image_plan", generate_image_plan)
    graph.add_node("generate_image_assets", generate_image_assets)
    graph.add_node("review_article_package", review_article_package)
    graph.add_node("build_final_package", build_final_package)
    graph.add_node("human_final_review", human_final_review)

    graph.add_edge(START, "load_account_profile")
    graph.add_edge("load_account_profile", "collect_game_hotspots")
    graph.add_edge("collect_game_hotspots", "normalize_and_cluster_topics")
    graph.add_edge("normalize_and_cluster_topics", "score_candidate_topics")
    graph.add_edge("score_candidate_topics", "human_select_topic")
    graph.add_conditional_edges(
        "human_select_topic",
        stop_if_topic_cancelled,
        {
            "research_selected_topic": "research_selected_topic",
            END: END,
        },
    )
    graph.add_edge("research_selected_topic", "route_analysis_depth")
    graph.add_edge("route_analysis_depth", "build_analysis_brief")
    graph.add_conditional_edges(
        "build_analysis_brief",
        should_enrich_ai_game,
        {
            "enrich_ai_game_signal": "enrich_ai_game_signal",
            "plan_article_outline": "plan_article_outline",
        },
    )
    graph.add_edge("enrich_ai_game_signal", "plan_article_outline")
    graph.add_edge("plan_article_outline", "write_article_draft")
    graph.add_edge("write_article_draft", "generate_image_plan")
    graph.add_edge("generate_image_plan", "generate_image_assets")
    graph.add_edge("generate_image_assets", "review_article_package")
    graph.add_edge("review_article_package", "build_final_package")
    graph.add_edge("build_final_package", "human_final_review")
    graph.add_edge("human_final_review", END)
    return graph


def build_auto_article_graph() -> StateGraph[GameArticleState]:
    """构造输入游戏名后自动生成文章包的简化图。

    该图复用完整流程的搜索、分析、写作、图片规划和风险审核节点，但跳过
    两个人工 interrupt，也不接入微信公众号发布。适合“输入游戏名 -> 搜热点 ->
    生成文章草稿”的日常用法。
    """

    graph = StateGraph(GameArticleState)
    graph.add_node("load_account_profile", load_account_profile)
    graph.add_node("plan_game_hotspot_queries", plan_game_hotspot_queries)
    graph.add_node("collect_game_hotspots", collect_game_hotspots)
    graph.add_node("normalize_and_cluster_topics", normalize_and_cluster_topics)
    graph.add_node("score_candidate_topics", score_candidate_topics)
    graph.add_node("select_topic_with_model", select_topic_with_model)
    graph.add_node("research_selected_topic", research_selected_topic)
    graph.add_node("route_analysis_depth", route_analysis_depth)
    graph.add_node("build_analysis_brief", build_analysis_brief)
    graph.add_node("enrich_ai_game_signal", enrich_ai_game_signal)
    graph.add_node("plan_article_outline", plan_article_outline)
    graph.add_node("write_article_draft", write_article_draft)
    graph.add_node("generate_image_plan", generate_image_plan)
    graph.add_node("generate_image_assets", generate_image_assets)
    graph.add_node("export_article_pdf", export_article_pdf)
    graph.add_node("build_article_result", build_article_result)

    graph.add_edge(START, "load_account_profile")
    graph.add_edge("load_account_profile", "plan_game_hotspot_queries")
    graph.add_edge("plan_game_hotspot_queries", "collect_game_hotspots")
    graph.add_edge("collect_game_hotspots", "normalize_and_cluster_topics")
    graph.add_edge("normalize_and_cluster_topics", "score_candidate_topics")
    graph.add_edge("score_candidate_topics", "select_topic_with_model")
    graph.add_edge("select_topic_with_model", "research_selected_topic")
    graph.add_edge("research_selected_topic", "route_analysis_depth")
    graph.add_edge("route_analysis_depth", "build_analysis_brief")
    graph.add_conditional_edges(
        "build_analysis_brief",
        should_enrich_ai_game,
        {
            "enrich_ai_game_signal": "enrich_ai_game_signal",
            "plan_article_outline": "plan_article_outline",
        },
    )
    graph.add_edge("enrich_ai_game_signal", "plan_article_outline")
    graph.add_edge("plan_article_outline", "write_article_draft")
    graph.add_edge("write_article_draft", "generate_image_plan")
    graph.add_edge("generate_image_plan", "generate_image_assets")
    graph.add_edge("generate_image_assets", "export_article_pdf")
    graph.add_edge("export_article_pdf", "build_article_result")
    graph.add_edge("build_article_result", END)
    return graph


def _resolve_selected_topic(
    candidates: Sequence[CandidateTopic],
    resume: TopicSelectionResume,
) -> CandidateTopic:
    """按 index 或标题解析人工选择，失败时给出明确错误。"""

    if resume.selected_index is not None:
        if 0 <= resume.selected_index < len(candidates):
            return candidates[resume.selected_index]
        raise ValueError(f"选题索引超出范围：{resume.selected_index}")
    if resume.selected_title:
        for candidate in candidates:
            if getattr(candidate, "title", None) == resume.selected_title:
                return candidate
        raise ValueError(f"候选选题不存在：{resume.selected_title}")
    raise ValueError("选择选题时必须提供 selected_topic_index 或 selected_topic_title")


compiled_graph = build_auto_article_graph().compile()
auto_article_graph = compiled_graph
