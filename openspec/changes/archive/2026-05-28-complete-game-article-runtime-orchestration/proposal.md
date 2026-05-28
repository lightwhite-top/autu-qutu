## Why

The current game article graph shows the intended workflow shape, but several runtime steps are still structural placeholders: LLM-backed agent nodes are not actually invoked, image generation is not part of the graph, AI-game enrichment is registered but not routed, and human review nodes do not yet use resumable LangGraph interrupts.

This change turns the workflow from a skeleton into a Studio-debuggable runtime orchestration that can run with real configured services, while preserving explicit state transitions and project-owned prompts.

## What Changes

- Connect article analysis, outline planning, long-form writing, image prompt planning, and risk review nodes to the configured LLM provider and task-specific model profiles.
- Add a conditional AI-game signal enrichment branch after analysis routing when selected topics involve AI/game intersections.
- Add image generation as an optional runtime node that uses the existing OpenAI-compatible image integration and shared `LLM_API_BASE` / `LLM_API_KEY`.
- Replace auto-approval placeholders with resumable LangGraph human interrupt behavior for topic selection and final package review.
- Keep Bocha search as the real hotspot search source, and make search/result quality controls explicit enough for workflow debugging.
- Update LangGraph Studio usage so developers can inspect graph execution, provide sample state, resume interrupts, and understand which nodes call real external APIs.
- Preserve the rule that runtime behavior is defined by repository code and prompt files, not Codex skills or external skill directories.

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `game-wechat-article-workflow`: Complete runtime orchestration for real LLM calls, AI-game enrichment routing, image generation, and resumable human review.
- `agent-and-provider-integration`: Require workflow nodes to execute through project-owned agent prompts and configured model profiles instead of placeholder prompt markers.
- `langgraph-debugging`: Require Studio-visible interrupt/resume and node execution behavior for the completed graph.
- `search-integration`: Add quality controls for Bocha-derived game热点 records used by the workflow.

## Impact

- Affected workflow modules:
  - `src/game_wechat_agent/workflows/game_article/graph.py`
  - `src/game_wechat_agent/workflows/game_article/nodes/*`
  - `src/game_wechat_agent/workflows/game_article/state.py`
  - `src/game_wechat_agent/workflows/common/*`
- Affected integrations:
  - `src/game_wechat_agent/llm/*`
  - `src/game_wechat_agent/integrations/image_generation/*`
  - `src/game_wechat_agent/integrations/search/*`
- Affected docs and configuration:
  - `docs/workflows/game-article.md`
  - `docs/workflows/langgraph-studio.md`
  - `.env.example`
  - `.env.langgraph.example`
  - `langgraph.json`
- Tests need to cover graph routing, interrupt behavior, LLM/image integration seams, Bocha result quality filtering, and final package assembly.
