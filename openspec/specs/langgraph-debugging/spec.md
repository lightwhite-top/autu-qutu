# langgraph-debugging Specification

## Purpose
TBD - created by archiving change add-bocha-search-and-langgraph-studio-debugging. Update Purpose after archive.
## Requirements
### Requirement: LangGraph Studio configuration

The project SHALL include LangGraph Studio-compatible configuration for the complete game article graph.

#### Scenario: Developer runs LangGraph dev server

- **GIVEN** project dependencies are installed
- **WHEN** the developer runs `uv run langgraph dev`
- **THEN** LangGraph discovers the game article graph from `langgraph.json`
- **AND** the graph can be inspected in LangGraph Studio
- **AND** the graph exposes all runtime nodes, conditional routes, and human interrupt points used by the article workflow

### Requirement: Compiled graph export

The game article workflow SHALL expose a compiled graph object for official LangGraph tooling.

#### Scenario: LangGraph CLI loads the graph

- **GIVEN** `langgraph.json` references the graph module
- **WHEN** LangGraph CLI imports the graph
- **THEN** it finds a compiled graph object suitable for Studio debugging
- **AND** the compiled graph includes interrupt-capable topic and final review nodes

### Requirement: Studio usage documentation

The project SHALL document how to run and debug the complete workflow with LangGraph Studio.

#### Scenario: Developer needs visual debugging

- **GIVEN** the developer wants to inspect workflow execution
- **WHEN** they read the debugging documentation
- **THEN** they can run the local dev server, open Studio, provide sample state, resume interrupts, and understand which calls may hit real external APIs
- **AND** the documentation includes sample payloads for topic approval and final review resume actions

### Requirement: Studio-safe local environment loading

The project SHALL provide a Studio-compatible environment loading path that avoids leaking secrets and avoids Windows encoding failures.

#### Scenario: Studio loads local environment

- **GIVEN** `.env.langgraph` is configured locally and ignored by Git
- **WHEN** LangGraph dev starts
- **THEN** it loads the local runtime variables without requiring Chinese comments to be parsed by the LangGraph CLI
- **AND** only `.env.langgraph.example` is committed as a placeholder template
