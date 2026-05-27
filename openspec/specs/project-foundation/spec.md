# project-foundation Specification

## Purpose
TBD - created by archiving change build-game-wechat-article-langgraph-system. Update Purpose after archive.
## Requirements
### Requirement: uv-based Python project

The system SHALL use `uv` as the default tool for creating the virtual environment, installing dependencies, locking dependencies, and running development commands.

#### Scenario: Developer creates the environment

- **GIVEN** a fresh checkout of the project
- **WHEN** the developer follows the documented setup commands
- **THEN** `uv` creates a local virtual environment and installs project dependencies
- **AND** the commands do not require manually invoking `pip` outside `uv`

### Requirement: Project-level AGENTS.md

The project SHALL include an `AGENTS.md` file before application code expands.

#### Scenario: Agent starts a development task

- **GIVEN** an agent or developer begins work in the repository
- **WHEN** they read `AGENTS.md`
- **THEN** they can identify coding rules, folder conventions, secret-handling rules, workflow extension rules, and verification commands

### Requirement: Scalable workflow directory layout

The source tree SHALL separate shared workflow infrastructure from concrete workflow implementations.

#### Scenario: A second workflow is added later

- **GIVEN** the game article workflow already exists
- **WHEN** a new workflow is added
- **THEN** it can be placed under a new `workflows/<workflow_name>/` module
- **AND** shared LLM, config, agent prompt, checkpointing, and review utilities are reused rather than duplicated

### Requirement: Secret-safe configuration

The project SHALL keep real API keys and secrets out of version control.

#### Scenario: LLM credentials are configured

- **GIVEN** the system needs a third-party LLM API key
- **WHEN** the developer configures local execution
- **THEN** the key is loaded from environment variables or `.env`
- **AND** only placeholder variable names are documented in `.env.example`

