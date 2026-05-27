# search-integration Specification

## Purpose
TBD - created by archiving change add-bocha-search-and-langgraph-studio-debugging. Update Purpose after archive.
## Requirements
### Requirement: Bocha search configuration

The system SHALL support Bocha AI Search API through environment-driven configuration.

#### Scenario: Bocha key is configured

- **GIVEN** `BOCHA_API_KEY` and Bocha search settings are configured
- **WHEN** the search client is created
- **THEN** it uses the configured API key, base URL, result count, freshness, and summary settings

### Requirement: Bocha result normalization

The system SHALL convert Bocha Web Search API results into the project's normalized search and hotspot records.

#### Scenario: Bocha returns web page results

- **GIVEN** a Bocha response with `webPages.value[]`
- **WHEN** the response is parsed
- **THEN** each item becomes a `SearchResult`
- **AND** each `SearchResult` can be converted into a `HotspotRecord`

### Requirement: Real search hotspot collection

The game article workflow SHALL collect real game-industry hotspots through Bocha when no caller-supplied `raw_hotspots` exist.

#### Scenario: Workflow starts without raw hotspots

- **GIVEN** Bocha is configured
- **AND** the workflow state does not include `raw_hotspots`
- **WHEN** the hotspot collection node runs
- **THEN** it queries Bocha using default game-industry queries
- **AND** it writes normalized hotspot records into workflow state

### Requirement: Missing search config failure

The system SHALL fail clearly when real search is required but Bocha is not configured.

#### Scenario: Bocha key is absent

- **GIVEN** the workflow state does not include `raw_hotspots`
- **AND** `BOCHA_API_KEY` is absent
- **WHEN** the hotspot collection node runs
- **THEN** it fails with a clear configuration error

