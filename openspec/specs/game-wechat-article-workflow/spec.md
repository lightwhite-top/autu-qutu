# game-wechat-article-workflow Specification

## Purpose
TBD - created by archiving change build-game-wechat-article-langgraph-system. Update Purpose after archive.
## Requirements
### Requirement: Browser-based game hotspot discovery

The system SHALL collect candidate hotspots from configurable game-industry sources using browser or search integrations.

#### Scenario: Hotspots are collected

- **GIVEN** source collectors are configured
- **WHEN** the workflow runs the hotspot discovery step
- **THEN** each collector returns normalized hotspot records
- **AND** each record includes source, URL, title, summary, observed time, popularity signal, and extraction confidence when available

### Requirement: Explainable topic filtering

The system SHALL deduplicate, cluster, and score game-industry topics with an explainable scoring breakdown.

#### Scenario: Candidate topics are ranked

- **GIVEN** normalized hotspot records
- **WHEN** the topic filtering step runs
- **THEN** the workflow produces ranked candidate topics
- **AND** each candidate includes a score breakdown covering player discussion heat, industry value, account fit, opinion potential, evidence availability, timeliness, and risk

### Requirement: Human topic approval

The workflow SHALL pause for resumable human approval before drafting an article.

#### Scenario: A human selects the topic

- **GIVEN** ranked candidate topics are available
- **WHEN** the workflow reaches the topic approval step
- **THEN** it emits a LangGraph interrupt payload containing candidates, score explanations, source summaries, and risk hints
- **AND** it resumes only after a topic is selected or the run is cancelled
- **AND** the resumed selection is validated against the available candidates before writing `selected_topic`

### Requirement: Article generation package

The workflow SHALL generate a WeChat article package for a selected game-industry topic using the configured runtime agents and integrations.

#### Scenario: A publish package is produced

- **GIVEN** a selected topic and research notes
- **WHEN** article generation completes
- **THEN** the final package includes title candidates, article summary, Markdown draft, source list, image prompts, generated image metadata when enabled, and review findings
- **AND** article drafting, image prompt planning, and risk review are produced by project-owned agent prompts through configured model profiles

### Requirement: Final human review

The workflow SHALL pause for final resumable human review before any publish or export action that could leave the local workspace.

#### Scenario: Final package is reviewed

- **GIVEN** an article package has been generated
- **WHEN** the workflow reaches final review
- **THEN** it emits a LangGraph interrupt payload containing the article package, generated image metadata, source list, review findings, and unresolved risks
- **AND** it requires explicit human approval before proceeding to publication-oriented integrations
- **AND** a rejection response records the rejection reason and prevents publication-oriented continuation

### Requirement: Conditional AI-game enrichment

The workflow SHALL conditionally run an AI-game signal enrichment node when the selected topic indicates AI/game relevance.

#### Scenario: AI-game topic is enriched

- **GIVEN** the selected topic tags, title, summary, or research notes indicate AI tools, AI-generated content, AI gameplay systems, AI companies, or AI infrastructure
- **WHEN** the analysis routing step completes
- **THEN** the workflow routes through the AI-game signal enrichment node
- **AND** the resulting enrichment brief is passed to outline planning and article drafting

#### Scenario: Non-AI topic skips enrichment

- **GIVEN** the selected topic has no AI/game relevance signals
- **WHEN** the analysis routing step completes
- **THEN** the workflow skips the AI-game enrichment node
- **AND** the workflow continues to outline planning without requiring an AI-game brief

### Requirement: Optional real image generation

The workflow SHALL optionally generate real image assets from approved image prompts through the configured image provider.

#### Scenario: Image generation is enabled

- **GIVEN** image generation is enabled for the run
- **AND** image provider credentials and model settings are configured
- **WHEN** image prompt planning completes
- **THEN** the workflow calls the configured image generation integration
- **AND** it records generated image metadata and local output paths in workflow state without committing binary outputs to version control

#### Scenario: Image generation is disabled

- **GIVEN** image generation is disabled for the run
- **WHEN** image prompt planning completes
- **THEN** the workflow skips external image generation
- **AND** the final package still includes cover and inline image prompts for manual or later generation
