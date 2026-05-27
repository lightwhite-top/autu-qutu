# Design: Bocha Search and LangGraph Studio Debugging

## Bocha Search Integration

The project already has generic search shapes:

```text
SearchQuery
SearchResult
HotspotRecord
BrowserSearchHotspotCollector
```

This change will rename or generalize browser wording where practical and add:

```text
src/game_wechat_agent/integrations/search/
  base.py
  bocha.py
```

`BochaSearchClient` will call:

```text
POST https://api.bochaai.com/v1/web-search
Authorization: Bearer <BOCHA_API_KEY>
Content-Type: application/json
```

The client will send:

```json
{
  "query": "<query>",
  "freshness": "oneWeek",
  "summary": true,
  "count": 8
}
```

Bocha `webPages.value[]` will map to:

```text
name      -> SearchResult.title
url       -> SearchResult.url
siteName  -> SearchResult.source
snippet   -> SearchResult.snippet
summary   -> SearchResult.snippet fallback or metadata
```

## Configuration

Add:

```text
BOCHA_API_KEY=
BOCHA_API_BASE=https://api.bochaai.com/v1/web-search
BOCHA_COUNT=8
BOCHA_FRESHNESS=oneWeek
BOCHA_SUMMARY=true
```

Real credentials remain local-only in `.env`.

## Workflow Wiring

`collect_game_hotspots` should behave as:

```text
if raw_hotspots exists:
  use caller-supplied records
else if bocha client is configured:
  run default game-industry queries through Bocha
else:
  fail with a clear configuration error
```

Default queries:

- 游戏行业 热点
- 游戏葡萄 GameLook 竞核 手游那点事
- TapTap 热门游戏 玩家讨论
- Steam 国产独立游戏
- 二游 版本更新 玩家舆论
- 游戏公司 财报 新品 商业化

## CLI

Add:

```text
uv run game-wechat-agent smoke-bocha
uv run game-wechat-agent collect-hotspots
```

`smoke-bocha` should execute one small query and print count/source/title summaries.
`collect-hotspots` should run default game queries and print normalized hotspot summaries.

## LangGraph Studio

Add:

```text
langgraph.json
```

The graph entry should point to a compiled graph object exported from:

```text
src/game_wechat_agent/workflows/game_article/graph.py
```

The graph module should expose:

```python
compiled_graph = build_graph().compile()
```

Document local usage:

```powershell
uv add --dev "langgraph-cli[inmem]"
uv run langgraph dev
```

If LangSmith tracing is desired, the user can set:

```text
LANGSMITH_TRACING=true
LANGSMITH_API_KEY=
LANGSMITH_PROJECT=
```

## Risks

- Bocha response shape may evolve; parsing should tolerate missing optional fields.
- Real search quality depends on query design and source coverage.
- `langgraph dev` may require package extras and network access during installation.
- Running the full graph from Studio may call real Bocha and model APIs, so docs must mark the cost/usage implications.

