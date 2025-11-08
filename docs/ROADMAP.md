# Delivery roadmap

Status: Stable planning baseline  
Knowledge Quality Level: Stable  

The [Design Bible](DIVIDENDOS_DESIGN_BIBLE.md) governs every sprint. A sprint is complete
only when its acceptance criteria and important tests pass.

The Investment Constitution and approved specification hierarchy take
precedence. Roadmap order never resolves an Open Question or authorizes a
production formula that has not been approved in the Requirements Registry.

## Current delivery checkpoint — 2025-11-08

- Local real-data Ranking and Company Detail: operational for seven explicitly
  confidence-labeled companies; 4,418 companies are evaluated.
- Point-in-time share basis: protected by unadjusted-price policy and exact
  evaluation/display date alignment.
- Windows launcher, encrypted investor workspace, portable release, and daily
  task: implemented and locally validated.
- Public Pages: application shell only; licensed/private real data remains
  excluded pending OQ-0022.
- Next release gate: connect the GitHub repository, run hosted Actions, deploy
  Pages, and record the resulting URL without weakening the private-data
  boundary.

## Sprint 1 — Foundation

Status: **in progress**

- Static GitHub Pages shell.
- Versioned data contract.
- Deterministic validation.
- Zero-recurring-data-fee private local profile with official EDINET and owner
  CSV acquisition boundaries.
- CI, Pages deployment, and reviewed data-update workflow.
- Design Bible, scoring contract, and architecture documentation.
- Repository branch protection.

Exit gate: tests run in GitHub Actions, Pages preview loads with relative paths,
and direct pushes to `main` are blocked.

## Sprint 2 — Ranking

- Make Ranking the default mobile decision surface.
- Sort by the approved display-only Investment Priority Index while preserving
  Company Quality and Buying Opportunity as independent visible columns.
- Filter by yield, dividend history, margin of safety, sector, liquidity,
  calculation state, Hard Exclusion, Risk, and investment state when the
  underlying evidence exists.
- Always show both score columns.
- Show exclusion state and risk warnings without score subtraction.
- Every index, score, price, yield, and warning opens its stored evidence.

Exit gate: ranking pure functions have unit tests and deterministic tie rules.

## Sprint 3 — Company Detail

- Score component evidence and periods.
- Ten-year company valuation history.
- Dividend history and KPI trend.
- Source freshness and calculation version.

Exit gate: every displayed number is traceable to source evidence.

## Sprint 4 — Scoring Engine

- Price-free Company Quality engine capped at 600.
- Independent Buying Opportunity engine capped at 400.
- Central constants; no unexplained magic numbers.
- CSV-to-score reproducibility.

Exit gate: boundary, missing-data, regression, and property tests pass.

## Sprint 5 — Risk Engine

- Independent warning rules and severity.
- Required Hard Exclusion rules.
- Evidence, dates, and reason codes.

Exit gate: no risk rule mutates a score and every exclusion overrides eligibility.

## Sprint 6 — Portfolio

- Status: **in progress**
- Private holdings import.
- Annual dividend income as primary KPI.
- Dividend growth, cut rate, total return, calendar, and concentration.
- Encrypted browser-local vault, backup/restore, and currency-separated gross
  dividend view under ADR-0010.

Exit gate: portfolio calculations are pure, currency-aware, and tested.

## Sprint 7 — Backtest

- Point-in-time data only.
- Dividend events, cuts, delistings, fees, and taxes modeled explicitly.
- No look-ahead or survivorship bias.

Exit gate: documented assumptions and bias tests pass.

## Sprint 8 — Data Update

- Provider-neutral adapters.
- EDINET filing acquisition and versioned owner/broker CSV mapping profiles.
- Immutable canonical Company, PriceHistory, DividendHistory,
  FinancialStatement, and CorporateAction schemas.
- Partial-data warnings, semantic differential update, and private ranking gate.
- Raw cache and normalized CSV/JSON.
- Provenance, freshness, retries, and failure quarantine.
- Pull-request review before publication.

Exit gate: update failure cannot overwrite the last known-good dataset.

## Sprint 9 — Optimization

- Accessibility, responsive behavior, and performance budgets.
- Data-size and caching optimization.
- Operational observability.

Exit gate: agreed accessibility and performance thresholds pass.

## Sprint 10 — Release

- Security and investment-disclaimer review.
- Operations runbook and recovery procedure.
- Coverage disclosure and versioned methodology.

Exit gate: production checklist is signed off and the release is tagged.
