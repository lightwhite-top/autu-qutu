"""LangGraph 工作流 checkpoint 辅助函数。"""

from __future__ import annotations

from langgraph.checkpoint.memory import InMemorySaver


def build_memory_checkpointer() -> InMemorySaver:
    """创建本地运行使用的内存 checkpointer。

    生产部署需要替换为持久化 checkpointer，确保人工审核暂停后可以跨进程恢复。
    """

    return InMemorySaver()
