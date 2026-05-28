# agent-and-provider-integration Specification

## Purpose
TBD - created by archiving change build-game-wechat-article-langgraph-system. Update Purpose after archive.
## Requirements
### Requirement: Third-party LLM provider support

The system SHALL support third-party LLM APIs through configurable provider settings and use those settings for workflow runtime agent calls.

#### Scenario: OpenAI-compatible provider is configured

- **GIVEN** `LLM_PROVIDER`, `LLM_API_BASE`, `LLM_API_KEY`, and model variables are set
- **WHEN** the application starts
- **THEN** it creates model clients using the configured provider values
- **AND** workflow nodes can invoke those clients through shared provider abstractions
- **AND** no source file contains the real API key

### Requirement: Task-specific model profiles

The system SHALL allow different model profiles for screening, reasoning, writing, review, image prompting, and image generation tasks.

#### Scenario: Workflow chooses a model profile

- **GIVEN** model profile variables are configured
- **WHEN** a workflow node runs
- **THEN** it requests the model profile appropriate to that node's task
- **AND** changing a profile does not require modifying workflow code
- **AND** the node records enough metadata to identify which profile category was used without exposing secrets

### Requirement: Project-owned dedicated agent prompts

The system SHALL define and execute runtime agent behavior through project-owned prompt files rather than Codex skills or external skill folders.

#### Scenario: Writing node uses the WeChat writer agent

- **GIVEN** the `WechatLongformWriter` prompt exists in the project
- **WHEN** the writing node prepares its model call
- **THEN** it loads the project-owned writer prompt
- **AND** it uses that prompt as the system or developer instruction for long-form WeChat article generation
- **AND** the generated output is parsed into the workflow's expected article fields

### Requirement: Deep analysis agent routing

The system SHALL route suitable topics through a dedicated game industry analysis agent before article drafting.

#### Scenario: Deep topic is detected

- **GIVEN** the selected topic involves a game product, company, genre, business model, or industry concept
- **WHEN** the analysis router evaluates the topic
- **THEN** it runs the `GameIndustryAnalyst` agent when deep analysis is selected
- **AND** the enriched analysis is passed to the outline and writing steps

### Requirement: Structured model output validation

The system SHALL validate LLM-backed node outputs before writing them to workflow state.

#### Scenario: Model output is valid

- **GIVEN** an LLM-backed workflow node receives a model response
- **WHEN** the response matches the expected schema
- **THEN** the node writes the parsed structured result to state
- **AND** downstream nodes consume structured fields instead of parsing ad hoc prose

#### Scenario: Model output is invalid

- **GIVEN** an LLM-backed workflow node receives malformed or incomplete output
- **WHEN** validation fails
- **THEN** the node retries or repair-prompts according to configured retry policy
- **AND** if validation still fails, the workflow raises a clear node-specific error

### Requirement: No runtime dependency on development assistant skills

The system SHALL NOT require Codex skills, personal prompt folders, IDE-specific agents, or external skill repos to execute the workflow.

#### Scenario: Workflow runs in CI or production

- **GIVEN** the project dependencies and environment variables are available
- **WHEN** the article workflow runs outside a developer's Codex environment
- **THEN** it can execute using only repository-owned code and prompt files
- **AND** no `.codex/skills` or user-global skill directory is required
