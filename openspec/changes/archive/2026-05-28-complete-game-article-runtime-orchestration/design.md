## Context

The repository now contains a uv-managed Python project, a `game_article` LangGraph workflow, project-owned agent prompts, OpenAI-compatible LLM and image integration scaffolding, Bocha search integration, and LangGraph Studio configuration.

The current graph is intentionally explicit and easy to inspect, but several nodes still return deterministic scaffold text rather than calling the configured LLM provider. The topic and final review nodes also auto-approve rather than using LangGraph's interrupt/resume model. This creates a gap between the visible workflow shape and the production-style behavior the project needs.

Important constraints:

- Runtime behavior must be defined by repository code, configuration, and prompt files, not Codex skills or personal global prompt directories.
- External calls must remain isolated behind `llm/` and `integrations/`.
- The workflow must remain explicit in LangGraph; do not replace it with a free-form conversational supervisor.
- No mock data should be used for real integration smoke tests; missing credentials should fail clearly.
- Code comments and user-facing documentation should be Chinese.

## Goals / Non-Goals

**Goals:**

- Execute dedicated agent prompts through configured model profiles for analysis, AI-game enrichment, writing, image prompt planning, and risk review.
- Add a conditional AI-game enrichment path when the selected topic indicates AI/game relevance.
- Add optional real image generation after prompt planning, using `LLM_API_BASE` and `LLM_API_KEY` shared with the LLM provider.
- Replace placeholder human approval nodes with resumable LangGraph interrupts for topic selection and final package review.
- Keep the graph inspectable in LangGraph Studio, including interrupt payloads and resume inputs.
- Add tests around routing, state shape, error handling, and integration seams without committing secrets or generated artifacts.

**Non-Goals:**

- Directly publishing to WeChat or any external CMS.
- Replacing Bocha with another search provider.
- Introducing Codex skills, external skill repos, or IDE-only prompts as runtime dependencies.
- Building a custom UI separate from LangGraph Studio.
- Guaranteeing fully automated publish decisions; final human approval remains mandatory.

## Decisions

### 1. Keep the graph explicit and add conditional edges

The workflow will remain a `StateGraph` with named nodes. The AI-game enrichment step will be added as a concrete node, with conditional routing after `route_analysis_depth` or after initial analysis planning.

Alternative considered: use a supervisor agent to choose the next step dynamically. This is rejected because the project requires repeatable, inspectable workflow behavior and clear Studio debugging.

### 2. Use repository-owned agent prompts through a small invocation service

Each LLM-backed node will load an `AgentDefinition` from `agents/registry.py`, resolve its `ModelProfileName`, and call a shared LLM invocation helper. The helper will accept structured inputs and request structured JSON outputs where practical.

Alternative considered: direct OpenAI-compatible client calls inside each node. This is rejected because it would duplicate provider, retry, and profile selection logic.

### 3. Add state fields for structured intermediate outputs

`GameArticleState` will be extended with fields such as `ai_game_brief`, `title_candidates`, `article_summary`, `image_assets`, `human_review_requests`, and node metadata. Pydantic models will be preferred for publish-package components and generated assets.

Alternative considered: store all model outputs as raw strings. This is rejected because downstream nodes need stable fields for review, Studio inspection, and tests.

### 4. Use LangGraph interrupt payloads for human review

`human_select_topic` and `human_final_review` will emit interrupt payloads containing the options, risks, and expected resume schema. On resume, they will validate the supplied selection or approval decision and update state.

Alternative considered: continue auto-approval or read approval from environment variables. This is rejected because the workflow must be safe for real content generation and visually debuggable.

### 5. Make image generation optional but real

The workflow will always generate image prompts. Actual image generation will run only when configuration or workflow state enables it. When enabled, it must call the real configured image integration. Generated files or binary outputs should be written under ignored runtime output directories, while metadata and paths can be stored in state.

Alternative considered: always generate images. This is rejected because many Studio/debug runs only need article text and prompt planning, and image generation may be slower or more expensive.

### 6. Add Bocha quality filtering before topic scoring

The Bocha collector already returns real results. This change will add source/title/summary quality checks before scoring so low-quality spam-like results can be excluded or downgraded with explicit reasons.

Alternative considered: leave filtering entirely to the LLM. This is rejected because search noise should be reduced before costly model calls.

## Risks / Trade-offs

- Real LLM and image calls can be slow or costly -> expose per-run controls and document which nodes call external APIs.
- Structured model output can fail validation -> retry once with repair guidance, then fail with a clear error containing the node name.
- Interrupt payload schemas can drift from docs -> cover them with workflow tests and update Studio documentation with sample resume payloads.
- Bocha filtering could remove useful niche sources -> record filter reasons and allow explicit caller-supplied `raw_hotspots` to bypass search collection when needed.
- Image generation output formats may vary by provider -> normalize metadata in the integration layer and keep binary output paths outside version control.

## Migration Plan

1. Extend state models and shared invocation utilities.
2. Convert existing placeholder nodes into provider-backed nodes while keeping deterministic unit-test seams.
3. Add AI-game conditional routing and image-generation node.
4. Replace auto-approval with interrupt/resume behavior.
5. Update Studio docs and sample payloads.
6. Run lint, type checks, tests, OpenSpec validation, and real smoke tests for configured Bocha/LLM/image services.

Rollback is straightforward because this is pre-production: revert the change commit, or disable image generation and use caller-supplied `raw_hotspots` for constrained debugging.

## Open Questions

- Should generated image binaries be written to `outputs/images/` or a workflow-run-specific package directory under `artifacts/`?
- What exact article output schema should be required from `WechatLongformWriter`: full Markdown only, or separate title/summary/body/source mapping fields?
- Should the AI-game enrichment branch trigger only on tags, or also on LLM classification of the selected topic?
