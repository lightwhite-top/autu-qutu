# agent-and-provider-integration Specification

## Purpose
TBD - created by archiving change build-game-wechat-article-langgraph-system. Update Purpose after archive.
## Requirements
### Requirement: Third-party LLM provider support

The system SHALL support third-party LLM APIs through configurable provider settings.

#### Scenario: OpenAI-compatible provider is configured

- **GIVEN** `LLM_PROVIDER`, `LLM_API_BASE`, `LLM_API_KEY`, and model variables are set
- **WHEN** the application starts
- **THEN** it creates model clients using the configured provider values
- **AND** no source file contains the real API key

### Requirement: Task-specific model profiles

The system SHALL allow different model profiles for screening, reasoning, writing, review, and image prompting tasks.

#### Scenario: Workflow chooses a model profile

- **GIVEN** model profile variables are configured
- **WHEN** a workflow node runs
- **THEN** it requests the model profile appropriate to that node's task
- **AND** changing a profile does not require modifying workflow code

### Requirement: Project-owned dedicated agent prompts

The system SHALL define runtime agent behavior through project-owned prompt files rather than Codex skills or external skill folders.

#### Scenario: Writing node uses the WeChat writer agent

- **GIVEN** the `WechatLongformWriter` prompt exists in the project
- **WHEN** the writing node prepares its model call
- **THEN** it loads the project-owned writer prompt
- **AND** it uses that prompt to guide long-form WeChat article generation

### Requirement: Deep analysis agent routing

The system SHALL route suitable topics through a dedicated game industry analysis agent before article drafting.

#### Scenario: Deep topic is detected

- **GIVEN** the selected topic involves a game product, company, genre, business model, or industry concept
- **WHEN** the analysis router evaluates the topic
- **THEN** it may run the `GameIndustryAnalyst` agent
- **AND** the enriched analysis is passed to the outline and writing steps

### Requirement: No runtime dependency on development assistant skills

The system SHALL NOT require Codex skills, personal prompt folders, IDE-specific agents, or external skill repos to execute the workflow.

#### Scenario: Workflow runs in CI or production

- **GIVEN** the project dependencies and environment variables are available
- **WHEN** the article workflow runs outside a developer's Codex environment
- **THEN** it can execute using only repository-owned code and prompt files
- **AND** no `.codex/skills` or user-global skill directory is required

