## MODIFIED Requirements

### Requirement: Real search hotspot collection

The game article workflow SHALL collect real game-industry hotspots through Bocha when no caller-supplied `raw_hotspots` exist, and SHALL apply quality controls before topic scoring.

#### Scenario: Workflow starts without raw hotspots

- **GIVEN** Bocha is configured
- **AND** the workflow state does not include `raw_hotspots`
- **WHEN** the hotspot collection node runs
- **THEN** it queries Bocha using default game-industry queries
- **AND** it converts search results into hotspot records
- **AND** it excludes or downgrades records that fail configured quality checks before writing records used for topic scoring

## ADDED Requirements

### Requirement: Search result quality filtering

The system SHALL apply explainable quality filtering to Bocha-derived hotspot records.

#### Scenario: Low-quality search result is filtered

- **GIVEN** a Bocha result has an empty title, empty summary, unsupported source domain, obvious spam pattern, or confidence below the configured threshold
- **WHEN** search results are converted into hotspot records
- **THEN** the system excludes the result or records a downgrade reason
- **AND** the final candidate topic list does not silently promote the low-quality result

#### Scenario: Caller supplies raw hotspots

- **GIVEN** the workflow state includes caller-supplied `raw_hotspots`
- **WHEN** the hotspot collection node runs
- **THEN** the workflow uses the supplied records without calling Bocha
- **AND** downstream normalization and scoring still validate the records before candidate ranking
