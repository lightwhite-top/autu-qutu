# Tasks

## 1. Project Foundation

- [x] 1.1 Create `AGENTS.md` with project-specific development rules, security constraints, workflow conventions, and verification requirements.
- [x] 1.2 Initialize a Python project with `uv`, including `pyproject.toml`, package metadata, and a reproducible lock file.
- [x] 1.3 Add `.gitignore` and `.env.example` for Python, uv, local caches, browser artifacts, and secrets.
- [x] 1.4 Create the source, tests, docs, agent prompt, and workflow directory structure.

## 2. Dedicated Agent Prompts

- [x] 2.1 Define project-owned prompt files for game industry analysis, WeChat long-form writing, AI-game signal enrichment, visual planning, and risk review.
- [x] 2.2 Implement an agent registry that maps workflow nodes to dedicated agent definitions and prompt files.
- [x] 2.3 Document that external skills may inform prompt design but are not runtime dependencies.
- [x] 2.4 Add tests or snapshots for required prompt output structures where practical.

## 3. LLM and Provider Configuration

- [x] 3.1 Add environment-driven settings for third-party LLM API base URL, API key, model names, timeouts, and retries.
- [x] 3.2 Define model profiles for screening, reasoning, writing, review, and image prompting.
- [x] 3.3 Add validation that fails fast when required credentials are missing at runtime.

## 4. LangGraph Workflow Architecture

- [x] 4.1 Define shared workflow state conventions and checkpointing strategy.
- [x] 4.2 Implement the game article workflow graph skeleton with explicit node boundaries.
- [x] 4.3 Add human approval interruption points for topic selection and final review.
- [x] 4.4 Keep workflow modules structured so future workflows can be added under `workflows/<name>/`.

## 5. Game Hotspot Discovery and Filtering

- [x] 5.1 Implement pluggable hotspot collector interfaces.
- [x] 5.2 Add initial browser/search collectors for game media and community sources.
- [x] 5.3 Normalize, deduplicate, and cluster hotspot records.
- [x] 5.4 Score topics using an explainable game-industry scoring model.

## 6. Article and Image Package Generation

- [x] 6.1 Research selected topics and preserve source URLs with timestamps.
- [x] 6.2 Route deep topics through the `GameIndustryAnalyst` agent before outlining.
- [x] 6.3 Use the `WechatLongformWriter` agent for long-form article drafting and polishing.
- [x] 6.4 Generate cover and inline image prompts through the `VisualDirector` agent, with optional later integration to an image provider.
- [x] 6.5 Produce a final publish package with article, titles, sources, image prompts, and review findings.

## 7. Verification

- [x] 7.1 Add unit tests for config loading, agent registry behavior, topic scoring, and state transitions.
- [x] 7.2 Add workflow-level tests with static real-shaped inputs and failure coverage for missing external data.
- [x] 7.3 Run linting, formatting, type checks, and tests through `uv`.
- [x] 7.4 Validate OpenSpec artifacts with `openspec validate --all --strict`.
