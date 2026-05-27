# langgraph-debugging Specification

## Purpose
TBD - created by archiving change add-bocha-search-and-langgraph-studio-debugging. Update Purpose after archive.
## Requirements
### Requirement: LangGraph Studio configuration

The project SHALL include LangGraph Studio-compatible configuration for the game article graph.

#### Scenario: Developer runs LangGraph dev server

- **GIVEN** project dependencies are installed
- **WHEN** the developer runs `uv run langgraph dev`
- **THEN** LangGraph discovers the game article graph from `langgraph.json`
- **AND** the graph can be inspected in LangGraph Studio

### Requirement: Compiled graph export

The game article workflow SHALL expose a compiled graph object for official LangGraph tooling.

#### Scenario: LangGraph CLI loads the graph

- **GIVEN** `langgraph.json` references the graph module
- **WHEN** LangGraph CLI imports the graph
- **THEN** it finds a compiled graph object suitable for Studio debugging

### Requirement: Studio usage documentation

The project SHALL document how to run and debug the workflow with LangGraph Studio.

#### Scenario: Developer needs visual debugging

- **GIVEN** the developer wants to inspect workflow execution
- **WHEN** they read the debugging documentation
- **THEN** they can run the local dev server, open Studio, provide sample state, and understand which calls may hit real external APIs

