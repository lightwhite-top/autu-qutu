# Change: Build Game WeChat Article LangGraph System

## Why

The project needs a maintainable article-generation system for a game-industry WeChat official account. The system should discover browser-based industry hotspots, filter and score topics, generate long-form articles, prepare image assets, and package output for human review or later publishing.

Because this is a new project and the user expects more workflows later, the initial work must establish project conventions first instead of building a one-off script. External writing and analysis skills can inform the design, but the runtime system should not depend on Codex skills or external skill folders. Project-owned agent prompts should define the actual production behavior.

## What Changes

- Establish a Python project using `uv` for dependency management and virtual environment creation.
- Add a project-level `AGENTS.md` that defines development, security, configuration, workflow, and verification rules before application code grows.
- Define a scalable source layout for multiple future LangGraph workflows.
- Build a LangGraph-based game-industry WeChat article workflow with browser hotspot discovery, topic filtering, research, article generation, image prompt generation, review, and final packaging.
- Integrate third-party LLM providers through configurable API base URLs, model names, and keys loaded from environment variables.
- Define project-owned dedicated agent prompts for game industry analysis, WeChat long-form writing, AI-game signal enrichment, visual planning, and review.
- Keep human approval points for topic selection and final article review.

## Scope

In scope:

- Project folder conventions and initial documentation.
- `uv`-based Python project setup.
- Environment-variable driven configuration for third-party LLM APIs.
- LangGraph workflow architecture for game WeChat article generation.
- Dedicated project prompts for analysis, writing, image planning, and review agents.
- Output package format for article draft, title candidates, image prompts, sources, and review notes.

Out of scope for the first implementation:

- Runtime dependency on Codex skills or other IDE/agent-tool skill systems.
- Direct automatic publishing to WeChat Official Account backend.
- Fully automated legal/compliance approval without human review.
- Paid data-provider integrations unless explicit credentials and contracts are provided later.
- Training or fine-tuning models.

## Success Criteria

- A new contributor can read `AGENTS.md` and understand how to develop, configure, test, and extend workflows.
- `uv` can create and manage the local virtual environment.
- LLM credentials are never committed and can be configured per provider through `.env` or environment variables.
- The game article workflow can run from a typed input state to a final publish package.
- Workflow steps are structured so future non-article LangGraph workflows can be added without reshaping the project.
- Dedicated agent prompts are versioned, reviewed, testable, and owned by this repository.

