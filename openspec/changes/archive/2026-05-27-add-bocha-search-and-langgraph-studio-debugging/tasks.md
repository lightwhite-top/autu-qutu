# Tasks

## 1. Configuration

- [x] 1.1 Add Bocha settings to `.env.example` with Chinese comments.
- [x] 1.2 Extend application settings with Bocha API key, base URL, count, freshness, and summary flags.
- [x] 1.3 Keep real Bocha credentials local-only through `.env`.

## 2. Search Integration

- [x] 2.1 Generalize search integration naming away from browser-only wording.
- [x] 2.2 Implement `BochaSearchClient`.
- [x] 2.3 Convert Bocha `webPages.value[]` responses into `SearchResult` and `HotspotRecord`.
- [x] 2.4 Add default game-industry search queries.

## 3. Workflow and CLI

- [x] 3.1 Wire `collect_game_hotspots` to use Bocha when no `raw_hotspots` are supplied.
- [x] 3.2 Add `smoke-bocha` CLI command.
- [x] 3.3 Add `collect-hotspots` CLI command.
- [x] 3.4 Preserve clear failure behavior when Bocha configuration is missing.

## 4. LangGraph Studio

- [x] 4.1 Add `langgraph-cli[inmem]` as a dev dependency.
- [x] 4.2 Expose a compiled graph object for Studio discovery.
- [x] 4.3 Add `langgraph.json`.
- [x] 4.4 Document `uv run langgraph dev` usage and Studio debugging workflow.

## 5. Verification

- [x] 5.1 Add tests for Bocha response parsing and hotspot conversion.
- [x] 5.2 Add tests for configuration validation and missing Bocha config behavior.
- [x] 5.3 Run `uv run ruff check .`.
- [x] 5.4 Run `uv run mypy src`.
- [x] 5.5 Run `uv run pytest`.
- [x] 5.6 Run `openspec validate --all --strict`.
- [x] 5.7 Run real `smoke-bocha` after `BOCHA_API_KEY` is configured.
