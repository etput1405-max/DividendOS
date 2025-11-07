---
document_id: TRACE-001
title: Requirements Traceability Matrix
version: 1.0
status: Stable
knowledge_quality_level: Stable
owner: Chief Architect
author: DividendOS Architecture
created: 2025-11-03
last_updated: 2025-11-03
review_required: true
review_date: Every release
approval_status: Approved baseline
confidence_level: Medium
supersedes: null
superseded_by: null
related_adrs: [ADR-0001, ADR-0002, ADR-0003]
related_requirements: [BUS-REQ-001, KPI-REQ-001, SCORE-REQ-001]
related_specifications: [REQ-REGISTRY]
---

# Requirements Traceability Matrix

`Not Implemented` means no verified implementation exists. `TBD` means the
design decision itself remains open.

| Requirement | Investment principle | Architecture component | Specification | Configuration | Data field | Algorithm | Implementation | Test | Documentation | ADR | Roadmap | Release |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BUS-REQ-001 | Sustainable income and controlled cuts | Whole system | Constitution | N/A | N/A | N/A | Partial foundation | Not Implemented | Constitution | ADR-0005 | All | Not Released |
| KPI-REQ-001 | Annual dividend income first | Portfolio KPI | Convention TBD | TBD | portfolio shares, annual dividend | Illustrative sum only | `assets/js/app.js` illustrative | Not Implemented production | Constitution, Product Areas | ADR-0005 | Portfolio | Not Released |
| SCORE-REQ-001 | Quality independent of price | Company Quality evaluator | `docs/SCORING.md` | `config/scoring.json` | company_quality | Formula TBD | Validation only | Existing maximum tests | Volume 05 | ADR-0003 | Scoring | Not Released |
| SCORE-REQ-002 | Buying condition separate | Buying Opportunity evaluator | `docs/SCORING.md` | `config/scoring.json` | buying_opportunity | Formula TBD | Validation only | Existing maximum tests | Volume 05 | ADR-0003 | Scoring | Not Released |
| SCORE-REQ-003 | Good company ≠ good price | Two evaluator ports | Architecture Specification | Separate config sections | two sibling objects | Not Implemented | Snapshot helper only | Independence test exists | Constitution, Volume 05 | ADR-0003 | Scoring | Not Released |
| VAL-REQ-001 | Compare company with itself | Buying Opportunity evaluator | Formula TBD | TBD | own-history percentile sample | Not Implemented | Illustrative field only | Not Implemented | Constitution, Scoring | ADR-0004 | Scoring | Not Released |
| RISK-REQ-001 | Warnings remain visible | Risk evaluator | Contract TBD | `config/risk_rules.json` candidate only | risk_engine sample | Not Implemented | Snapshot helper only | Non-interference test exists | Design Bible, Volume 05 | ADR-0003 | Risk | Not Released |
| RISK-REQ-002 | Disqualifiers outrank points | Eligibility gate | Rule evidence TBD | `config/exclusions.json` candidate only | hard_exclusions sample | Any-trigger gate | Eligibility helper | Exclusion test exists | Constitution, Volume 05 | ADR-0003 | Risk | Not Released |
| AI-REQ-001 | AI explains only | AI explanation adapter | Contract TBD | TBD | explanatory projection TBD | Not Implemented | Not Implemented | Not Implemented | Volume 08 AI | ADR-0003 | TBD | Not Released |
| REPRO-REQ-001 | Rules over emotion | Pipeline and evaluators | Architecture Specification | Version fields partial | source/as_of partial | Deterministic helper | Partial | Determinism test exists | Architecture, Volume 10 | ADR-0002 | Foundation/Data | Not Released |
| AUDIT-REQ-001 | Evidence before narrative | Audit/provenance | Data contract TBD | TBD | Partial sample evidence only | Not Implemented | Not Implemented | Not Implemented | Volume 06 | ADR-0002 | Detail/Data | Not Released |
| DATA-REQ-001 | Missingness visible | Validation | State contract TBD | TBD | Partial | Defensive validation | Partial | Missing-data tests exist | Architecture, Volume 06 | ADR-0002 | Data | Not Released |
| DATA-REQ-002 | Provider neutrality | Pipeline boundaries | Architecture Specification | N/A | source/output split | Normalize then evaluate | Partial; no acquisition | Integration test Not Implemented | Architecture, Volume 06 | ADR-0002 | Data | Not Released |
| DATA-REQ-003 | Auditable recoverable data | Raw/provenance/publication | Architecture Specification | `config/versions.json` planned | envelope metadata | Atomic write/checksum | In Progress | In Progress | Runbook | ADR-0007 | Phase 4–5 | Not Released |
| SEC-REQ-001 | Protect investor and licenses | Provider/publication boundary | Security baseline | Secret env names | Private/public classification | Allowlist planned | Partial | Not Implemented E2E | License Register | ADR-0007 | Phase 17 | Not Released |
| OPS-REQ-001 | Never lose execution state | Operations | Runbook | N/A | completion state | Handoff process | `PROJECT_COMPLETION_STATE.md` | Documentation test TBD | Operations docs | ADR-0007 | All phases | Not Released |
| OPS-REQ-002 | Sustainable no-subscription operation | Acquisition and private publication | Free Data Operating Model | `config/free_data_sources.json` | Owner CSV and EDINET raw records | Validate then normalize | In Progress | In Progress | Free Data Operating Model | ADR-0008 | Foundation/Data Update | Not Released |
| DATA-REQ-004 | Provider replaceability and domain isolation | Provider ports, Normalizers, CanonicalDataset | Data Provider and Canonical Schema | `config/broker_csv_mappings.json` | Company, PriceHistory, DividendHistory, FinancialStatement, CorporateAction | Provider snapshot then canonical normalization | In Progress | Provider/normalization/update tests defined; not run locally | Provider and Canonical Schema | ADR-0009 | Foundation/Data Update | Not Released |
| PORT-REQ-001 | Private income tracking | Encrypted browser workspace | Private Local Application Profile | `config/app.json` | Local holding and watchlist records | Currency-separated pure KPI functions | Implemented for local profile | JavaScript encryption/KPI tests and browser smoke pass | Volume 07, Security Baseline | ADR-0010 | Portfolio/Optimization | Local 0.3.0; Production not released |
| UI-REQ-001 | Evidence over predictions | Static presentation shell | Private Local Application Profile | `config/app.json` | Public fixture and local vault views | Independent ranking and coverage | Implemented for local profile | JavaScript and desktop/mobile browser smoke pass | Volume 07 | ADR-0010 | Foundation/Ranking/Detail/Portfolio | Local 0.3.0; Production not released |
