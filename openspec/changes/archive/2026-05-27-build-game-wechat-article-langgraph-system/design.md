# Design: Game WeChat Article LangGraph System

## Overview

The system will be a Python application organized around reusable LangGraph workflows. The first workflow targets game-industry WeChat article generation. It should be deterministic where business process control matters and agentic only inside bounded nodes.

External skills may be used as design inspiration during product thinking, but the application runtime will use project-owned prompts and dedicated agent definitions. This keeps the project independent from Codex, Claude Code, Cursor, or any other development assistant.

The guiding architecture is:

```text
project foundation
  - uv environment
  - AGENTS.md development rules
  - provider-neutral LLM config
  - workflow-oriented source layout
  - project-owned agent prompts

runtime workflow
  - browser hotspot discovery
  - game-topic normalization and scoring
  - human topic approval
  - research and fact collection
  - dedicated analysis and writing agents
  - image asset planning
  - review
  - publish package
```

## Proposed Project Layout

```text
.
|-- AGENTS.md
|-- README.md
|-- pyproject.toml
|-- uv.lock
|-- .env.example
|-- .gitignore
|-- openspec/
|-- src/
|   `-- game_wechat_agent/
|       |-- __init__.py
|       |-- config/
|       |   |-- settings.py
|       |   `-- providers.py
|       |-- llm/
|       |   |-- client_factory.py
|       |   `-- model_profiles.py
|       |-- agents/
|       |   |-- registry.py
|       |   |-- base.py
|       |   |-- game_industry_analyst.py
|       |   |-- wechat_longform_writer.py
|       |   |-- ai_game_signal_researcher.py
|       |   |-- visual_director.py
|       |   `-- risk_reviewer.py
|       |-- prompts/
|       |   `-- agents/
|       |       |-- game_industry_analyst.md
|       |       |-- wechat_longform_writer.md
|       |       |-- ai_game_signal_researcher.md
|       |       |-- visual_director.md
|       |       `-- risk_reviewer.md
|       |-- workflows/
|       |   |-- common/
|       |   |   |-- state.py
|       |   |   |-- checkpoints.py
|       |   |   `-- human_review.py
|       |   `-- game_article/
|       |       |-- graph.py
|       |       |-- state.py
|       |       |-- nodes/
|       |       |   |-- hotspot_collectors.py
|       |       |   |-- topic_filter.py
|       |       |   |-- research.py
|       |       |   |-- analysis.py
|       |       |   |-- writer.py
|       |       |   |-- images.py
|       |       |   `-- review.py
|       |       `-- prompts/
|       |-- integrations/
|       |   |-- browser/
|       |   |-- image_generation/
|       |   `-- wechat/
|       `-- cli.py
|-- tests/
|   |-- unit/
|   `-- workflows/
`-- docs/
    |-- architecture.md
    |-- prompt-guidelines.md
    `-- workflows/
```

This layout leaves room for future workflows under `src/game_wechat_agent/workflows/<workflow_name>/` while sharing provider config, agent definitions, prompt conventions, checkpointing, and human review utilities.

## LangGraph Workflow Shape

```text
START
  |
  v
load_account_profile
  |
  v
collect_game_hotspots
  |
  v
normalize_and_cluster_topics
  |
  v
score_candidate_topics
  |
  v
human_select_topic
  |
  v
research_selected_topic
  |
  v
route_analysis_depth
  |-- quick_context
  `-- game_industry_analyst
  |
  v
plan_article_outline
  |
  v
wechat_longform_writer
  |
  v
visual_director
  |
  v
risk_reviewer
  |
  v
human_final_review
  |
  v
END
```

The graph should use explicit state transitions for the main flow. Agent autonomy should be constrained to node internals, such as summarizing search results, drafting a section, or reviewing a package.

## Dedicated Agents

The project should define dedicated agent prompts instead of loading external skill files at runtime.

| Agent | Runtime role | Prompt source |
| --- | --- | --- |
| `GameIndustryAnalyst` | Deep analysis for game products, companies, genres, monetization, player communities, and market shifts. | `src/game_wechat_agent/prompts/agents/game_industry_analyst.md` |
| `WechatLongformWriter` | WeChat article drafting, title ideation, section transitions, narrative pacing, and final polish. | `src/game_wechat_agent/prompts/agents/wechat_longform_writer.md` |
| `AIGameSignalResearcher` | Optional enrichment for topics involving AI and games. | `src/game_wechat_agent/prompts/agents/ai_game_signal_researcher.md` |
| `VisualDirector` | Cover and inline image prompt planning based on article angle and visual constraints. | `src/game_wechat_agent/prompts/agents/visual_director.md` |
| `RiskReviewer` | Fact, source quality, copyright, rumor, tone, and compliance review. | `src/game_wechat_agent/prompts/agents/risk_reviewer.md` |

External skills can be used as reference material when drafting these prompts, but the committed prompt files are the source of truth. This avoids runtime ambiguity and makes prompts reviewable in pull requests.

## Game Hotspot Sources

The initial discovery design should support pluggable source collectors:

- Game media: 游戏葡萄, GameLook, 竞核, 手游那点事, 触乐, 游研社.
- Community and player discussion: 微博, B站, TapTap, 贴吧, 小红书, 抖音.
- Product and market signals: Steam charts, SteamDB, TapTap rankings, App Store rankings, 七麦, 点点数据.
- Company signals: official sites and announcements from major studios and publishers.
- Overseas signals: IGN, GamesIndustry.biz, Game Developer, Sensor Tower public reports.

Each collector should emit a normalized hotspot record with source, URL, title, summary, observed time, popularity signal, and extraction confidence.

## Topic Scoring

The first scoring model should be explainable:

```text
score =
  player_discussion_heat * 0.20
+ industry_value * 0.20
+ account_fit * 0.20
+ opinion_potential * 0.15
+ evidence_availability * 0.10
+ timeliness * 0.10
- risk_score * 0.05
```

The output should include score breakdowns so a human can understand why a topic was recommended.

## Prompt Ownership Strategy

Prompts are product code. They should be stored, reviewed, and tested like application logic.

Rules:

- Do not make Codex skills, IDE prompts, or personal global prompt folders part of runtime behavior.
- Keep agent prompts in project source control under `src/game_wechat_agent/prompts/agents/`.
- Keep agent prompt files specific to runtime behavior, not development-agent instructions.
- Add prompt tests or snapshot checks for critical output structure.
- When an external prompt or skill inspires an agent, rewrite and adapt it into a project-owned prompt with clear scope.

## LLM Provider Configuration

The system should assume third-party OpenAI-compatible or provider-specific APIs.

Configuration requirements:

- API keys must come from environment variables or `.env`, never committed source files.
- `.env.example` should document required variables without real secrets.
- Provider settings should support API base URL, model name, timeout, retry count, and feature flags.
- Model profiles should separate tasks such as `reasoning`, `writing`, `screening`, and `image_prompting`.

Example variable names:

```text
LLM_PROVIDER=openai_compatible
LLM_API_BASE=https://example-provider/v1
LLM_API_KEY=
LLM_REASONING_MODEL=
LLM_WRITING_MODEL=
LLM_SCREENING_MODEL=
IMAGE_PROVIDER=
IMAGE_API_KEY=
IMAGE_MODEL=
```

## Human Review Points

The workflow should pause for human approval at least twice:

- Topic selection after candidate scoring.
- Final package review before any publishing or export action.

These pauses should be implemented with LangGraph persistence/checkpointing so the workflow can resume from saved state.

## Output Package

The final package should include:

- Selected topic and score breakdown.
- Title candidates.
- Article summary.
- Markdown article draft.
- Cover image prompt and optional generated image metadata.
- Inline image prompts if requested.
- Source list with URLs and extraction timestamps.
- Review findings and unresolved risks.

## Risks and Tradeoffs

- Browser scraping is brittle; source collectors should be isolated and replaceable.
- Game industry content can involve copyright, rumors, leaked information, and community conflict; review nodes must surface source quality and risk.
- Project-owned prompts require deliberate maintenance, but they are easier to review and test than hidden global assistant skills.
- Full automation of publishing is intentionally deferred because WeChat publishing has account, compliance, and operational risks.

