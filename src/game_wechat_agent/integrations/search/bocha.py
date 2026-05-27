"""博查 AI Search API 客户端。"""

from __future__ import annotations

import httpx
from pydantic import HttpUrl, TypeAdapter

from game_wechat_agent.config.providers import BochaSettings
from game_wechat_agent.integrations.search.base import SearchQuery, SearchResult

HTTP_URL_ADAPTER: TypeAdapter[HttpUrl] = TypeAdapter(HttpUrl)


class BochaSearchClient:
    """调用博查 Web Search API 的搜索客户端。"""

    def __init__(self, settings: BochaSettings) -> None:
        self._settings = settings

    def search(self, query: SearchQuery) -> list[SearchResult]:
        """执行一次博查搜索并返回标准化结果。"""

        payload = {
            "query": query.query,
            "freshness": self._settings.freshness,
            "summary": self._settings.summary,
            "count": self._settings.count,
        }
        headers = {"Authorization": f"Bearer {self._settings.api_key}"}
        with httpx.Client(timeout=self._settings.timeout_seconds) as client:
            response = client.post(str(self._settings.api_base), json=payload, headers=headers)
            response.raise_for_status()
        return parse_bocha_results(response.json(), query)


def parse_bocha_results(raw: dict[str, object], query: SearchQuery) -> list[SearchResult]:
    """解析博查响应中的 `webPages.value[]`。"""

    web_pages = _web_pages_payload(raw)
    if not isinstance(web_pages, dict):
        return []
    values = web_pages.get("value")
    if not isinstance(values, list):
        return []

    results: list[SearchResult] = []
    for item in values:
        if not isinstance(item, dict):
            continue
        title = _string_value(item.get("name")) or _string_value(item.get("title"))
        snippet = _string_value(item.get("summary")) or _string_value(item.get("snippet"))
        if not title or not snippet:
            continue
        source = _string_value(item.get("siteName")) or query.source
        results.append(
            SearchResult(
                title=title,
                url=_url_value(item.get("url")),
                snippet=snippet,
                source=source,
                tags=query.tags,
            )
        )
    return results


def _web_pages_payload(raw: dict[str, object]) -> object:
    """兼容博查顶层和 `data` 包裹两种响应结构。"""

    if isinstance(raw.get("webPages"), dict):
        return raw["webPages"]
    data = raw.get("data")
    if isinstance(data, dict):
        return data.get("webPages")
    return None


def _string_value(value: object) -> str | None:
    """把博查可选字段转成非空字符串。"""

    if isinstance(value, str) and value.strip():
        return value.strip()
    return None


def _url_value(value: object) -> HttpUrl | None:
    """把博查 URL 字段转换成 Pydantic HttpUrl。"""

    raw = _string_value(value)
    if raw is None:
        return None
    return HTTP_URL_ADAPTER.validate_python(raw)
