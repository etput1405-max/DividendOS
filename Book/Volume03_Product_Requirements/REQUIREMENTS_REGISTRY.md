---
document_id: REQ-REGISTRY
title: DividendOS Requirements Registry
version: 1.0
status: Stable
knowledge_quality_level: Stable
owner: Chief Architect
author: DividendOS Architecture
created: 2025-11-03
last_updated: 2025-11-03
review_required: true
review_date: TBD
approval_status: Approved baseline
confidence_level: High
supersedes: null
superseded_by: null
related_adrs: [ADR-0001, ADR-0002, ADR-0003, ADR-0004, ADR-0005]
related_requirements: []
related_specifications: [CONST-001, DIVIDENDOS-DESIGN-BIBLE, ARCH-SPEC-001]
---

# Requirements Registry

Status values are `Approved`, `Proposed`, `Implemented`, `Verified`,
`Deprecated`, and `Rejected`. `Approved` does not imply implemented.

## BUS-REQ-001 — Purpose

- Description: DividendOS shall support sustainable growth of annual dividend
  income while controlling dividend-cut risk and supporting long-term wealth formation.
- Rationale: Core reason for the product's existence.
- Priority: Constitutional
- Status: Approved
- Source: Investment Constitution
- Acceptance Criteria: Every product KPI and roadmap proposal declares how it
  supports this purpose and does not redefine DividendOS as a price predictor.
- Related Architecture: Domain evaluation and Portfolio KPI boundaries
- Related Specification: Investment Constitution
- Related Tests: Not Implemented
- Related Roadmap: All sprints
- Open Questions: OQ-0006

## KPI-REQ-001 — Primary KPI

- Description: Annual dividend income shall be the primary KPI.
- Rationale: Aligns the system with sustainable income growth.
- Priority: Constitutional
- Status: Approved; illustrative gross forecast calculation exists
- Source: Investment Constitution
- Acceptance Criteria: Dashboard and Portfolio place annual dividend income
  ahead of total return; calculation convention is versioned and disclosed.
- Related Architecture: Portfolio KPI domain
- Related Specification: OQ-0006 pending detailed convention
- Related Tests: Not Implemented for production convention
- Related Roadmap: Portfolio
- Open Questions: OQ-0006

## SCORE-REQ-001 — Company Quality maximum

- Description: Company Quality shall have a maximum of 600 points and evaluate
  business quality without current price or valuation inputs.
- Rationale: Keeps business quality stable when price changes.
- Priority: Invariant
- Status: Implemented for maximum validation; formula TBD
- Source: Investment Constitution
- Acceptance Criteria: Configuration maximum equals 600; validation rejects
  totals outside 0–600; approved Company Quality inputs contain no market valuation.
- Related Architecture: Company Quality evaluator
- Related Specification: `docs/SCORING.md`
- Related Tests: `tests/test_evaluation.py`, `tests/test_validate_data.py`
- Related Roadmap: Scoring Engine
- Open Questions: OQ-0002

## SCORE-REQ-002 — Buying Opportunity maximum

- Description: Buying Opportunity shall have a maximum of 400 points.
- Rationale: Preserves the approved score structure.
- Priority: Invariant
- Status: Implemented for maximum validation; formula TBD
- Source: Investment Constitution
- Acceptance Criteria: Configuration maximum equals 400 and validation rejects
  totals outside 0–400.
- Related Architecture: Buying Opportunity evaluator
- Related Specification: `docs/SCORING.md`
- Related Tests: `tests/test_evaluation.py`, `tests/test_validate_data.py`
- Related Roadmap: Scoring Engine
- Open Questions: OQ-0003

## SCORE-REQ-003 — Score independence

- Description: Company Quality and Buying Opportunity shall not share score
  inputs, calculation rules, configuration weights, or mutation paths.
- Rationale: A good company and a good price are different questions.
- Priority: Invariant
- Status: Partially Implemented; production engines not implemented
- Source: Investment Constitution
- Acceptance Criteria: Changing one score input cannot alter the other result;
  separate contracts and tests exist.
- Related Architecture: Independent domain evaluators
- Related Specification: Architecture Specification
- Related Tests: `tests/test_evaluation.py`
- Related Roadmap: Scoring Engine
- Open Questions: OQ-0002, OQ-0003

## VAL-REQ-001 — Own-history valuation

- Description: Buying Opportunity shall primarily compare the company with its
  own historical valuation rather than rely on a simple market-average comparison.
- Rationale: Valuation norms differ by company and business model.
- Priority: Invariant
- Status: Approved; production algorithm Not Implemented
- Source: Investment Constitution
- Acceptance Criteria: Approved valuation rules identify the company's history
  window, metric, data coverage, and treatment of structural change.
- Related Architecture: Buying Opportunity evaluator
- Related Specification: `docs/SCORING.md`
- Related Tests: Not Implemented
- Related Roadmap: Scoring Engine
- Open Questions: OQ-0003

## RISK-REQ-001 — Risk independence

- Description: Risk Engine shall emit warnings, severity, evidence, and
  monitoring information without changing either score.
- Rationale: Risks must remain visible rather than become hidden deductions.
- Priority: Invariant
- Status: Partially Implemented; sample model only
- Source: Investment Constitution
- Acceptance Criteria: Risk output has no score mutation path and includes the
  approved risk contract when implemented.
- Related Architecture: Risk evaluator
- Related Specification: Design Bible
- Related Tests: `tests/test_evaluation.py`
- Related Roadmap: Risk Engine
- Open Questions: OQ-0004

## RISK-REQ-002 — Hard Exclusion priority

- Description: Hard Exclusion shall run before eligibility, ranking, and
  purchase-candidate publication and shall outrank every score.
- Rationale: Disqualifying evidence cannot be compensated by points.
- Priority: Invariant
- Status: Partially Implemented
- Source: Investment Constitution
- Acceptance Criteria: Any triggered rule prevents ranking eligibility while
  preserving exclusion reason and evidence.
- Related Architecture: Eligibility gate
- Related Specification: Design Bible
- Related Tests: `tests/test_evaluation.py`
- Related Roadmap: Risk Engine
- Open Questions: OQ-0004

## AI-REQ-001 — Explanation-only AI

- Description: AI shall explain rule-based results and shall not create scores,
  rules, exclusions, warnings, or missing financial values.
- Rationale: Preserve determinism, auditability, and human governance.
- Priority: Invariant
- Status: Approved; AI feature Not Implemented
- Source: Investment Constitution
- Acceptance Criteria: AI has read-only access to an allowlisted explanatory
  projection and no investment-decision write path.
- Related Architecture: AI explanation boundary
- Related Specification: Volume 08 AI
- Related Tests: Not Implemented
- Related Roadmap: TBD
- Open Questions: OQ-0009

## REPRO-REQ-001 — Reproducibility

- Description: The same canonical input, configuration, and rule version shall
  produce the same evaluation result.
- Rationale: Enables audit, regression testing, and historical replay.
- Priority: Critical
- Status: Partially Implemented
- Source: Architecture Specification
- Acceptance Criteria: Outputs include versions and deterministic tests pass
  without network or AI dependency.
- Related Architecture: Normalization and domain evaluation
- Related Specification: Architecture Specification
- Related Tests: `tests/test_evaluation.py`
- Related Roadmap: Foundation and Data Update
- Open Questions: Schema and version policy TBD

## AUDIT-REQ-001 — Score traceability

- Description: Every score shall be traceable to inputs, source, as-of date,
  formula, configuration/rule versions, component points, missing values,
  warnings, and exclusion reasons.
- Rationale: A numeric result without evidence is not trustworthy.
- Priority: Critical
- Status: Not Implemented
- Source: Architecture Specification
- Acceptance Criteria: A complete audit record can reproduce and explain an
  evaluation without chat history.
- Related Architecture: Provenance, evaluation audit, publication
- Related Specification: Data contract TBD
- Related Tests: Not Implemented
- Related Roadmap: Company Detail, Scoring, Data Update
- Open Questions: OQ-0005

## DATA-REQ-001 — Missing-data transparency

- Description: Missing, stale, invalid, unsupported, and not-applicable values
  shall not be silently converted to zero, false, or eligible.
- Rationale: Hidden missingness corrupts investment decisions.
- Priority: Critical
- Status: Partially Implemented in validation/eligibility helper
- Source: Architecture Specification
- Acceptance Criteria: Data states are explicit and rule-specific missing-data
  behavior is versioned and tested.
- Related Architecture: Validation and canonical contracts
- Related Specification: Data Dictionary TBD
- Related Tests: `tests/test_evaluation.py`, `tests/test_validate_data.py`
- Related Roadmap: Data Update
- Open Questions: OQ-0011

## DATA-REQ-002 — Acquisition/evaluation separation

- Description: Data acquisition shall be separate from normalization,
  validation, derived metrics, evaluation, publication, and presentation.
- Rationale: Protect rules from provider coupling and permit reproducible replay.
- Priority: Critical
- Status: Partially Implemented; external acquisition Not Implemented
- Source: Architecture Specification
- Acceptance Criteria: Provider adapters cannot call domain score logic and
  domain logic cannot import provider/network dependencies.
- Related Architecture: Clean Architecture pipeline
- Related Specification: Architecture Specification
- Related Tests: Not Implemented integration test
- Related Roadmap: Data Update
- Open Questions: OQ-0005

## DATA-REQ-003 — Provenance and atomic publication

- Description: Every generated dataset shall record schema/provider/as-of/build/
  rule/config versions and checksum; failed validation shall not overwrite the
  last-known-good artifact.
- Rationale: Production data must be recoverable and auditable.
- Priority: Critical
- Status: Approved; foundation implementation in progress
- Source: Production v1.0 scope
- Acceptance Criteria: Raw payload and manifest are written atomically,
  checksums verify, invalid input is quarantined, and rollback is tested.
- Related Architecture: Raw storage, provenance, publication
- Related Specification: Architecture Specification
- Related Tests: Provider/pipeline tests in progress
- Related Roadmap: Production Phase 4–5
- Open Questions: OQ-0005

## SEC-REQ-001 — Secret and license-safe publication

- Description: Secrets and contract-restricted provider data shall never enter
  source control, public JSON, frontend assets, logs, or public artifacts.
- Rationale: Credential leakage and unauthorized redistribution are release blockers.
- Priority: Critical
- Status: Approved; partially implemented through boundaries/ignore policy
- Source: Security baseline and Data License Register
- Acceptance Criteria: Secret scans pass, logs redact credentials, public
  artifact allowlist passes, and license register approves every public field.
- Related Architecture: Provider and publication adapters
- Related Specification: Security and Privacy Baseline
- Related Tests: Not Implemented end-to-end
- Related Roadmap: Production Phase 17
- Open Questions: OQ-0005, OQ-0007

## OPS-REQ-001 — Durable completion state

- Description: Every production Phase shall update completion state, last
  successful operations, blockers, exact next actions, and release status.
- Rationale: Work must resume without chat history and must not overclaim readiness.
- Priority: Critical
- Status: Implemented in documentation; operational automation TBD
- Source: Production v1.0 execution mandate
- Acceptance Criteria: `PROJECT_COMPLETION_STATE.md` is current at each handoff.
- Related Architecture: Operations
- Related Specification: Operations Runbook
- Related Tests: Documentation validation TBD
- Related Roadmap: All production Phases
- Open Questions: OQ-0010

## OPS-REQ-002 - Zero-recurring-data-fee operation

- Description: DividendOS shall provide a private local operating profile that
  requires no paid market-data subscription and does not rely on unapproved
  scraping or redistribution.
- Rationale: The owner requires a sustainable no-subscription operating path.
- Priority: Critical
- Status: Approved; acquisition foundation in progress
- Source: Project-owner direction dated 2025-11-04
- Acceptance Criteria: Owner CSV validation and official EDINET acquisition
  boundaries pass tests; private data remains outside Git/public artifacts; a
  live EDINET check and real owner CSV import are recorded; coverage and
  freshness gaps remain explicit.
- Related Architecture: Acquisition, private raw storage, provenance,
  publication boundary
- Related Specification: `docs/architecture/FREE_DATA_OPERATING_MODEL.md`
- Related Tests: Provider and publication-boundary tests in progress
- Related Roadmap: Sprint 1, Sprint 8
- Open Questions: OQ-0019

## DATA-REQ-004 - Provider-neutral canonical analysis boundary

- Description: Every external or local data source shall implement the
  DataProvider acquisition port, and every analysis engine shall consume only
  immutable canonical Company, PriceHistory, DividendHistory,
  FinancialStatement, and CorporateAction schemas.
- Rationale: Data sources must remain replaceable without changing investment
  logic or leaking vendor semantics into scores.
- Priority: Critical
- Status: Approved; implementation in progress
- Source: Project-owner direction dated 2025-11-04
- Acceptance Criteria: EDINETProvider, CSVProvider, and
  FutureMarketDataProvider satisfy one fetch contract; normalizers produce
  canonical records; analysis modules do not import Provider modules; partial
  datasets produce warnings; public artifacts exclude private canonical data.
- Related Architecture: Provider ports, normalization, canonical domain model,
  evaluation boundary
- Related Specification:
  `docs/architecture/DATA_PROVIDER_AND_CANONICAL_SCHEMA.md`
- Related Tests: Provider contract, normalization, dependency, quality, and
  differential-update tests
- Related Roadmap: Sprint 1, Sprint 8
- Open Questions: OQ-0019, OQ-0020

## PORT-REQ-001 — Encrypted local investor workspace

- Description: DividendOS shall provide a browser-local encrypted workspace for
  holdings and watchlist records without transmitting private records.
- Rationale: The zero-fee static architecture must remain useful without placing
  sensitive financial data in source control or public artifacts.
- Priority: Critical
- Status: Approved for implementation
- Source: Project-owner completion direction dated 2025-11-04
- Acceptance Criteria: Authenticated encryption at rest; session-only key;
  encrypted backup/restore; explicit lock/delete; currency-separated gross
  annual dividend KPI; no private network request.
- Related Architecture: Presentation security boundary and portfolio domain
- Related Specification:
  `docs/architecture/PRIVATE_LOCAL_APPLICATION_PROFILE.md`
- Related Tests: JavaScript portfolio and vault tests
- Related Roadmap: Sprint 6, Sprint 9
- Open Questions: OQ-0006 and OQ-0017 remain for tax/FX/forecast conventions

## UI-REQ-001 — Truthful operational application shell

- Description: DividendOS shall expose every Design Bible surface while clearly
  distinguishing implemented capabilities, synthetic demonstration results, and
  features blocked by unresolved decisions.
- Rationale: A daily-use OS must provide coherent navigation without presenting
  placeholders or synthetic outputs as completed investment analysis.
- Priority: High
- Status: Approved for implementation
- Source: Project-owner completion direction dated 2025-11-04
- Acceptance Criteria: Responsive and keyboard-operable Dashboard, Ranking,
  Company Detail, Portfolio, Watchlist, Backtest gate, Coverage, and Settings;
  no opaque total-score default; visible source/freshness/status.
- Related Architecture: Presentation
- Related Specification:
  `docs/architecture/PRIVATE_LOCAL_APPLICATION_PROFILE.md`
- Related Tests: JavaScript domain tests and browser smoke test
- Related Roadmap: Sprint 1–3, Sprint 6, Sprint 9
- Open Questions: Production calculation and backtest questions remain blocking
