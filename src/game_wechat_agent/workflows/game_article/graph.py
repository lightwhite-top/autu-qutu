"""游戏行业微信公众号文章工作流的 LangGraph 骨架。"""

from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from game_wechat_agent.workflows.game_article.nodes.analysis import (
    build_analysis_brief,
    plan_article_outline,
    route_analysis_depth,
)
from game_wechat_agent.workflows.game_article.nodes.hotspot_collectors import collect_game_hotspots
from game_wechat_agent.workflows.game_article.nodes.images import generate_image_plan
from game_wechat_agent.workflows.game_article.nodes.research import research_selected_topic
from game_wechat_agent.workflows.game_article.nodes.review import (
    build_final_package,
    review_article_package,
)
from game_wechat_agent.workflows.game_article.nodes.topic_filter import (
    normalize_and_cluster_topics,
    score_candidate_topics,
)
from game_wechat_agent.workflows.game_article.nodes.writer import write_article_draft
from game_wechat_agent.workflows.game_article.state import AccountProfile, GameArticleState


def load_account_profile(state: GameArticleState) -> GameArticleState:
    """没有外部传入公众号定位时加载默认定位。"""

    if "account_profile" in state:
        return {}
    return {"account_profile": AccountProfile()}


def human_select_topic(state: GameArticleState) -> GameArticleState:
    """选题确认节点。

    当前骨架要求调用方在进入节点前已经写入候选列表。后续接入 LangGraph
    interrupt 后，这里会暂停等待人工选择。
    """

    candidates = state.get("candidate_topics", [])
    if not candidates:
        raise ValueError("没有可供人工选择的候选选题")
    return {"selected_topic": candidates[0], "topic_review_status": "approved"}


def human_final_review(state: GameArticleState) -> GameArticleState:
    """最终人工审核节点。"""

    if "final_package" not in state:
        raise ValueError("没有可供审核的最终文章包")
    return {"final_review_status": "approved"}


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
    graph.add_node("plan_article_outline", plan_article_outline)
    graph.add_node("write_article_draft", write_article_draft)
    graph.add_node("generate_image_plan", generate_image_plan)
    graph.add_node("review_article_package", review_article_package)
    graph.add_node("build_final_package", build_final_package)
    graph.add_node("human_final_review", human_final_review)

    graph.add_edge(START, "load_account_profile")
    graph.add_edge("load_account_profile", "collect_game_hotspots")
    graph.add_edge("collect_game_hotspots", "normalize_and_cluster_topics")
    graph.add_edge("normalize_and_cluster_topics", "score_candidate_topics")
    graph.add_edge("score_candidate_topics", "human_select_topic")
    graph.add_edge("human_select_topic", "research_selected_topic")
    graph.add_edge("research_selected_topic", "route_analysis_depth")
    graph.add_edge("route_analysis_depth", "build_analysis_brief")
    graph.add_edge("build_analysis_brief", "plan_article_outline")
    graph.add_edge("plan_article_outline", "write_article_draft")
    graph.add_edge("write_article_draft", "generate_image_plan")
    graph.add_edge("generate_image_plan", "review_article_package")
    graph.add_edge("review_article_package", "build_final_package")
    graph.add_edge("build_final_package", "human_final_review")
    graph.add_edge("human_final_review", END)
    return graph


compiled_graph = build_graph().compile()
