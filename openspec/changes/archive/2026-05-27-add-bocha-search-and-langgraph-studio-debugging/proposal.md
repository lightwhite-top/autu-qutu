# Change: Add Bocha Search and LangGraph Studio Debugging

## Why

The game WeChat article workflow needs real hotspot discovery instead of caller-supplied hotspot records. The user chose Bocha AI Search API for Chinese search coverage and domestic access characteristics, and explicitly does not want local browser automation for search.

The project also needs LangChain/LangGraph official visual workflow debugging so the graph can be inspected, invoked, and debugged in LangGraph Studio during development.

## What Changes

- Add Bocha AI Search API configuration.
- Implement a provider-specific `BochaSearchClient` that converts Bocha search results into the existing `SearchResult` and `HotspotRecord` shapes.
- Add CLI commands for Bocha smoke testing and game hotspot collection.
- Wire the game article workflow to collect real hotspots from Bocha when raw hotspots are not supplied.
- Add `langgraph.json` and expose a compiled graph entry for LangGraph Studio.
- Document how to run `langgraph dev` and inspect the workflow in Studio.

## Scope

In scope:

- Bocha Web Search API integration.
- Environment variables for Bocha API key, base URL, count, freshness, and summary behavior.
- Real search smoke test and hotspot collection commands.
- LangGraph Studio local development configuration.
- Tests for result conversion, configuration, and workflow wiring using static response fixtures.

Out of scope:

- Local browser search.
- SerpAPI integration.
- Automatic WeChat publishing.
- Paid or authenticated game community crawling.

## Success Criteria

- `uv run game-wechat-agent smoke-bocha` can call Bocha with the configured key.
- `uv run game-wechat-agent collect-hotspots` returns real game-industry hotspot records from Bocha.
- The game article graph can run with Bocha-collected hotspots when no `raw_hotspots` are provided.
- `langgraph dev` can discover the configured graph from `langgraph.json`.
- Existing linting, typing, tests, and OpenSpec validation pass.

