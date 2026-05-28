## 1. State and Runtime Contracts

- [x] 1.1 Extend `GameArticleState` and Pydantic models for AI-game brief, structured article output, generated image metadata, review decisions, and node execution metadata.
- [x] 1.2 Add typed human resume payload models for topic selection and final package approval or rejection.
- [x] 1.3 Update docs describing the final workflow state fields and publish package structure.

## 2. LLM-backed Agent Invocation

- [x] 2.1 Add a shared workflow LLM invocation helper that resolves `AgentDefinition`, model profile, prompt content, retries, and structured output validation.
- [x] 2.2 Convert `build_analysis_brief` to call the `GameIndustryAnalyst` agent when deep analysis is selected.
- [x] 2.3 Implement the `AIGameSignalResearcher` node and route its structured output into outline planning.
- [x] 2.4 Convert `plan_article_outline` to use structured research, analysis brief, and optional AI-game brief.
- [x] 2.5 Convert `write_article_draft` to call `WechatLongformWriter` and parse title candidates, summary, Markdown body, and source mapping.
- [x] 2.6 Convert `review_article_package` to call `RiskReviewer` and parse blocking risks, warnings, suggestions, and source issues.

## 3. Graph Orchestration

- [x] 3.1 Add explicit conditional routing for AI-game enrichment without replacing the graph with a supervisor agent.
- [x] 3.2 Add optional image generation node after image prompt planning and before risk review.
- [x] 3.3 Ensure `compiled_graph` remains discoverable by `langgraph.json` and includes all new nodes and conditional edges.
- [x] 3.4 Preserve deterministic behavior for caller-supplied `raw_hotspots` and clear errors for missing required configuration.

## 4. Human Interrupts

- [x] 4.1 Replace `human_select_topic` auto-approval with LangGraph interrupt payload generation and resume validation.
- [x] 4.2 Replace `human_final_review` auto-approval with LangGraph interrupt payload generation and approval/rejection handling.
- [x] 4.3 Add tests for valid resume, invalid selection, final rejection, and cancellation behavior.
- [x] 4.4 Update LangGraph Studio documentation with sample interrupt and resume payloads.

## 5. Image Generation

- [x] 5.1 Extend image generation settings if needed while keeping image API base and key shared with `LLM_API_BASE` and `LLM_API_KEY`.
- [x] 5.2 Implement image generation execution using the existing OpenAI-compatible image integration.
- [x] 5.3 Store image files under ignored runtime output folders and keep only metadata or paths in workflow state.
- [x] 5.4 Add tests for disabled image generation, missing image configuration, and successful metadata normalization.

## 6. Search Quality Controls

- [x] 6.1 Add explainable quality filters for Bocha-derived hotspot records, including empty fields, spam-like titles, unsupported sources, and low confidence.
- [x] 6.2 Record filter or downgrade reasons for debugging and review.
- [x] 6.3 Add tests for Bocha result filtering and caller-supplied `raw_hotspots` validation.

## 7. Verification

- [x] 7.1 Run `uv run ruff check .`.
- [x] 7.2 Run `uv run mypy src`.
- [x] 7.3 Run `uv run pytest`.
- [x] 7.4 Run `openspec.cmd validate --all --strict`.
- [x] 7.5 Run real `smoke-bocha` with configured Bocha credentials.
- [x] 7.6 Run real LLM smoke through the workflow invocation helper.
- [x] 7.7 Run real image generation smoke with `gpt-image-2` and timeout long enough for the configured provider.
- [x] 7.8 Start `uv run langgraph dev` and verify Studio can load the graph with new nodes and interrupt points.
