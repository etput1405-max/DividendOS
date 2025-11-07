---
document_id: ARCH-SPEC-001
title: DividendOS Software Architecture and Specification
version: 1.1
status: Stable
knowledge_quality_level: Stable
owner: Chief Software Architect
author: DividendOS Architecture
created: 2025-11-03
last_updated: 2025-11-03
review_required: true
review_date: 2026-05-03
approval_status: Approved baseline
confidence_level: High
supersedes: docs/ARCHITECTURE.md
superseded_by: null
related_adrs: [ADR-0001, ADR-0002, ADR-0006, ADR-0009]
related_requirements: [REPRO-REQ-001, AUDIT-REQ-001, DATA-REQ-001, DATA-REQ-002, DATA-REQ-004]
related_specifications: [CONST-001, DIVIDENDOS-DESIGN-BIBLE]
---

# DividendOS Software Architecture & Specification

Authority: subordinate to `AGENTS.md`, the Investment Constitution, and the
DividendOS Design Bible.

## 1. Purpose

This document translates DividendOS's mission into durable system boundaries.
It defines responsibilities and dependency rules, not unapproved investment
formulas. Unknown financial thresholds remain Open Questions.

## 2. Architectural goals

- Preserve investment philosophy independently of frameworks and providers.
- Make every score and warning reproducible from versioned inputs and rules.
- Prevent Company Quality, Buying Opportunity, Risk, and Hard Exclusion from
  leaking into one another.
- Allow data providers and UI technology to change without rewriting domain
  policy.
- Remain operable on GitHub Pages and GitHub Actions until a documented ADR
  changes the deployment model.
- Keep ten-year maintainability ahead of short-term feature volume.

## 3. Architecture style

DividendOS adopts Clean Architecture as its directional model:

```text
Acquisition → Raw → Provenance → Normalization → Validation
→ Derived Metrics → Hard Exclusion → Eligibility
→ Company Quality | Buying Opportunity | Risk Engine
→ Publication → UI → Optional AI Explanation
```

Dependencies point inward. Domain policy must not import browser, GitHub,
network, filesystem, vendor SDK, or AI dependencies.

## 4. Bounded responsibilities

### 4.1 Acquisition

Retrieves provider-specific source material and records retrieval metadata. It
does not normalize, score, interpret, or publish.

### 4.2 Raw storage

Preserves immutable source payloads or faithful snapshots with provenance.
Retention policy and storage location are TBD.

### 4.3 Normalization

Converts provider-specific fields into versioned canonical records. It does not
assign scores or warnings.

### 4.4 Validation and derived metrics

Validation makes missing, stale, invalid, unsupported, and not-applicable
states explicit. Derived metrics are calculated from canonical facts before
investment rules and retain lineage to their inputs.

### 4.5 Domain evaluation

Contains deterministic, configuration-driven rules:

- Hard Exclusion eligibility
- Company Quality, maximum 600
- Buying Opportunity, maximum 400
- independent Risk Engine warnings
- Portfolio KPI calculations

Each capability has separate input and output contracts.

Hard Exclusion is the eligibility gate and runs before scores are published as
ranking candidates. Company Quality, Buying Opportunity, and Risk Engine remain
independent of one another even when evaluated in one pipeline.

### 4.6 Publication

Builds privacy-reviewed, static read models for GitHub Pages. It excludes
secrets, raw licensed payloads, and private portfolio data.

### 4.7 Presentation

Renders published read models. It may format, filter, and sort but must not
invent financial values or recalculate policy rules differently from the
domain layer.

### 4.8 AI explanation

Consumes already-evaluated evidence and creates optional explanations. It has
no write path to scores, rules, warnings, exclusions, or canonical data.

## 5. Dependency rules

- Domain modules depend only on language standard libraries and explicit value
  objects/configuration.
- Acquisition adapters implement interfaces owned by the application boundary.
- Provider payloads never enter scoring functions directly.
- UI reads published contracts, never provider responses.
- AI reads explanatory projections, never mutable evaluation objects.
- Configuration is versioned and validated before use.
- Side effects live at system boundaries; core calculations are pure.
- Inputs are treated as immutable.

## 6. Investment invariants

1. Hard Exclusion is evaluated before ranking eligibility.
2. Company Quality contains no market-price or valuation inputs.
3. Buying Opportunity contains no Company Quality score or components.
4. Risk warnings do not add, subtract, cap, or replace scores.
5. AI does not determine any investment decision field.
6. Annual dividend income is the primary portfolio KPI.
7. Same input, configuration, and calculation version produce the same output.

Any change to an invariant requires a Design Bible change, not only an ADR.

## 7. Contract strategy

Every durable record should eventually include:

- `schema_version`
- stable entity or security identifier
- `as_of`
- source and retrieval metadata
- transformation version
- rule/configuration version
- calculation timestamp where relevant
- data-quality state

Canonical dataset JSON Schema 0.2.0 and immutable Python value objects are
implemented for Company, PriceHistory, DividendHistory, FinancialStatement,
and CorporateAction. Stable entity-identifier policy and schema migration
policy remain TBD.

## 8. Rule Engine

Rules are configuration-driven where configuration improves auditability.
Executable formulas remain typed, tested code when JSON would obscure intent.
Configuration cannot execute arbitrary code.

Each rule requires:

- stable rule ID;
- version;
- purpose;
- required inputs;
- deterministic predicate or formula;
- output contract;
- evidence fields;
- missing-data behavior;
- tests;
- approval history.

Formal score formulas and thresholds remain TBD.

## 9. Error and missing-data policy

Systems must distinguish:

- valid value;
- not applicable;
- missing;
- stale;
- invalid;
- provider failure;
- unsupported.

Unknown data must not silently become zero, false, or eligible. Exact behavior
for each investment rule remains an Open Question.

## 10. Testing architecture

- Unit: pure rules, boundaries, and calculations
- Integration: acquisition-to-normalization and build pipelines
- Regression: approved historical fixtures and calculation versions
- Snapshot: published contracts and stable UI read models
- Performance: portfolio size, coverage size, build duration, page budgets

Tests cannot certify unapproved formulas. Test fixtures must identify whether
they are illustrative, synthetic, or production-derived.

## 11. Deployment architecture

Current baseline:

- static HTML/CSS/JavaScript on GitHub Pages;
- Python processing in GitHub Actions;
- JSON/CSV artifacts;
- PR-reviewed data updates;
- no runtime backend or public secret.

A runtime backend, database, authentication system, or AI service requires a
new ADR and security/privacy review.

## 12. Security and privacy

- Never commit credentials or private portfolio records.
- Publish allowlisted artifacts rather than the entire repository long-term.
- Minimize workflow permissions.
- Pin third-party actions according to the future supply-chain policy.
- Respect source licensing and redistribution terms.
- Treat portfolio holdings as sensitive financial data.

Threat model and retention policy are TBD.

## 13. Quality attributes

Priority order:

1. Correctness and auditability
2. Reproducibility
3. Maintainability
4. Security and privacy
5. Availability and recoverability
6. Accessibility and usability
7. Performance

Quantitative service and performance targets are TBD.

## 14. Change protocol

Before implementation:

1. identify governing requirement;
2. update specification and relevant Book volume;
3. record an ADR for significant architecture decisions;
4. record decision date, rationale, and change condition;
5. resolve or register Open Questions;
6. define acceptance tests;
7. implement through a pull request.

## 15. Current state

The repository contains a private real-data Provider pipeline, canonical store,
Evaluation Formula v1, encrypted local workspace, data-empty public profile,
tests, and Actions. Current data coverage and qualitative evidence are still
insufficient for a complete Production v1 ranking. EDINET XBRL normalization
also remains incomplete.

## 16. Open Questions

Canonical unresolved questions are maintained in
`Book/OPEN_QUESTIONS.md`. This document does not independently close them.
