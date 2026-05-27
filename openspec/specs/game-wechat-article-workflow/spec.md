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

The workflow SHALL pause for human approval before drafting an article.

#### Scenario: A human selects the topic

- **GIVEN** ranked candidate topics are available
- **WHEN** the workflow reaches the topic approval step
- **THEN** it pauses and presents candidates with score explanations
- **AND** it resumes only after a topic is selected or the run is cancelled

### Requirement: Article generation package

The workflow SHALL generate a WeChat article package for a selected game-industry topic.

#### Scenario: A publish package is produced

- **GIVEN** a selected topic and research notes
- **WHEN** article generation completes
- **THEN** the final package includes title candidates, article summary, Markdown draft, source list, image prompts, and review findings

### Requirement: Final human review

The workflow SHALL pause for final human review before any publish or export action that could leave the local workspace.

#### Scenario: Final package is reviewed

- **GIVEN** an article package has been generated
- **WHEN** the workflow reaches final review
- **THEN** it presents the article package and unresolved risks
- **AND** it requires explicit human approval before proceeding to publication-oriented integrations

