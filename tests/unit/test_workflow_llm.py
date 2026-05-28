from __future__ import annotations

from game_wechat_agent.workflows.common.llm import _extract_json_object


def test_extract_json_object_ignores_thinking_prefix() -> None:
    content = '<think>先分析搜索词。</think>{"queries":[{"query":"穿越火线 热点"}]}'

    assert _extract_json_object(content) == '{"queries":[{"query":"穿越火线 热点"}]}'


def test_extract_json_object_reads_markdown_code_block() -> None:
    content = '```json\n{"message":"ok"}\n```'

    assert _extract_json_object(content) == '{"message":"ok"}'


def test_extract_json_object_trims_explanatory_suffix() -> None:
    content = '结果如下：{"message":"ok"}\n解释：已完成。'

    assert _extract_json_object(content) == '{"message":"ok"}'
