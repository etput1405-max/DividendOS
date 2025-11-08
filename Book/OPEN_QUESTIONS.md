---
document_id: OQ-REGISTER
title: Open Questions Register
version: 2.1
status: Stable
knowledge_quality_level: Stable
owner: Knowledge Steward
author: DividendOS Architecture
created: 2025-11-03
last_updated: 2025-11-06
review_required: true
review_date: TBD
approval_status: Approved process
confidence_level: High
supersedes: Open Questions Register 1.0
superseded_by: null
related_adrs: [ADR-0001]
related_requirements: []
related_specifications: []
---

# Open Questions Register

Canonical status values: `OPEN`, `PROPOSED`, `RESOLVED`, `REJECTED`.
An Open Question is not permission to invent a default.

## OQ-0001 — Specification authority hierarchy

- Question: What is the formal authority order?
- Background: Earlier governance placed the Design Bible first.
- Why It Matters: Conflicts require deterministic resolution.
- Affected Areas: All knowledge and implementation.
- Available Options: Bible-first; AGENTS-first hierarchy; no hierarchy.
- Recommendation: AGENTS-first approved hierarchy.
- Blocking / Non-Blocking: Resolved.
- Owner: Project Owner
- Status: RESOLVED
- Resolution: The nine-level order in `AGENTS.md`.
- Related ADR: ADR-0001

## OQ-0002 — Company Quality methodology

- Question: What components, weights, formulas, periods, and transformations
  constitute the 600-point Company Quality score?
- Background: The owner authorized a reproducible professional Evaluation
  Formula v1 on 2025-11-05.
- Why It Matters: Production scoring cannot be audited without a methodology.
- Affected Areas: Scoring, Data, Company Detail, Ranking, Backtest.
- Available Options: Uniform model; sector families; hybrid common/specialized model.
- Recommendation: Research a common core plus explicitly justified sector modules.
- Blocking / Non-Blocking: Resolved for non-financial operating companies in v1.
- Owner: Chief Investment Architect
- Status: RESOLVED
- Resolution: `docs/SCORING_V1.md`, `config/scoring.json`, and ADR-0012 define
  the v1 metrics, weights, normalization, missing-data treatment, and scope.
- Related ADR: ADR-0012

## OQ-0003 — Buying Opportunity methodology

- Question: What formulas, weights, history windows, outlier rules, and
  structural-break handling constitute the 400-point score?
- Background: Own-history comparison and the deterministic v1 algorithm are approved.
- Why It Matters: Valuation results can change materially with methodology.
- Affected Areas: Scoring, Data, Ranking, Backtest.
- Available Options: Percentiles; z-scores; bands; metric ensemble.
- Recommendation: Compare alternatives using point-in-time historical evidence.
- Blocking / Non-Blocking: Resolved for v1; data history can still make an
  individual company not calculable.
- Owner: Chief Investment Architect
- Status: RESOLVED
- Resolution: ADR-0012 adopts own-history percentiles with explicit observation,
  history, winsorization, missingness, and tie-break rules.
- Related ADR: ADR-0012

## OQ-0004 — Risk and Hard Exclusion evidence policy

- Question: Which sources, thresholds, severities, confidence levels, expiry
  rules, and evidence standards govern warnings and exclusions?
- Background: Quantitative v1 rules are approved. Complete primary evidence
  collection for qualitative exclusions remains incomplete.
- Why It Matters: False negatives can expose capital; false positives can hide opportunities.
- Affected Areas: Risk, Exclusion, Monitoring, Ranking.
- Available Options: Fully manual; fully automated; automated detection with review.
- Recommendation: Versioned deterministic detection with review for severe qualitative events.
- Blocking / Non-Blocking: Quantitative v1 resolved; qualitative evidence
  coverage remains blocking for broad formal ranking eligibility.
- Owner: Chief Investment Architect
- Status: OPEN
- Resolution: Quantitative thresholds and unknown/triggered/not-triggered states
  are defined by ADR-0012. Source coverage and reviewed evidence expiry remain open.
- Related ADR: ADR-0012, ADR-0013

## OQ-0005 — Production data sources and cadence

- Question: Which operating model governs Production v1 data acquisition?
- Background: Current data is illustrative only.
- Why It Matters: Data rights and quality determine operational viability.
- Affected Areas: Data, Operations, Coverage, Audit.
- Available Options: Paid provider; free local-first hybrid; public-data service.
- Recommendation: Adopt the zero-recurring-data-fee private local-first model.
- Blocking / Non-Blocking: Resolved for operating model; field coverage is
  tracked by OQ-0019.
- Owner: Data Steward
- Status: RESOLVED
- Resolution: ADR-0008 selects official EDINET acquisition plus owner-controlled
  CSV inputs, with private-by-default storage and no paid provider requirement.
- Related ADR: ADR-0008

## OQ-0020 - Broker CSV profile evidence

- Question: Which current export kind, encoding, filename pattern, and headers
  define SBI Securities, Rakuten Securities, and Monex Securities profiles?
- Background: Official sources confirm multiple CSV export functions, but a
  transaction CSV, holdings CSV, and comparison CSV have different semantics.
- Why It Matters: A transaction execution price cannot be substituted for
  daily OHLC, and a holdings snapshot cannot create price history.
- Affected Areas: CSVProvider, Broker CSV Mapper, PriceHistory, Portfolio,
  Coverage.
- Available Options: Redacted current header samples; broker-maintained formal
  specification; owner-defined canonical export.
- Recommendation: Keep each broker profile registered but disabled until the
  owner supplies a redacted header-only sample and identifies the export screen.
- Blocking / Non-Blocking: Blocking activation of broker-specific mappings;
  canonical CSV compatibility remains available.
- Owner: Data Steward and Project Owner
- Status: OPEN
- Resolution: Unresolved.
- Related ADR: ADR-0009

## OQ-0006 — Dividend-income calculation convention

- Question: How are forecast/actual, gross/net tax, FX, special dividends,
  payment dates, and revisions represented?
- Background: Annual dividend income is primary; detailed convention is not approved.
- Why It Matters: KPI comparisons require one disclosed calculation basis.
- Affected Areas: Dashboard, Portfolio, Calendar, Forecast.
- Available Options: Multiple explicit views; one primary convention plus alternatives.
- Recommendation: Store atomic events and expose separately labeled views.
- Blocking / Non-Blocking: Blocking production Portfolio KPI.
- Owner: Chief Investment Architect
- Status: OPEN
- Resolution: Unresolved.
- Related ADR: ADR-0005

## OQ-0007 — Portfolio privacy model

- Question: Where are holdings stored, encrypted, backed up, exported, and
  isolated from public Pages?
- Background: Holdings are sensitive financial information.
- Why It Matters: Public leakage is unacceptable.
- Affected Areas: Portfolio, Import/Export, Security, Operations.
- Available Options: Browser-local; encrypted repository; private backend.
- Recommendation: Threat-model options before implementing Portfolio.
- Blocking / Non-Blocking: Resolved for the browser-local profile; a backend or
  synchronization service requires a new decision.
- Owner: Security Owner
- Status: RESOLVED
- Resolution: ADR-0010 selects an encrypted browser-local vault, session-only
  key, encrypted backup/restore, no private-data network path, and explicit
  lock/delete lifecycle.
- Related ADR: ADR-0010

## OQ-0019 - Free import profiles and field coverage

- Question: Which owner/broker CSV layouts and evidence sources cover each
  required master, price, dividend, financial, and corporate-action field?
- Background: ADR-0008 fixes the operating model but cannot invent the owner's
  available export formats or rights.
- Why It Matters: Incorrect mapping or missing adjustments can corrupt
  valuation history, dividend analysis, and point-in-time results.
- Affected Areas: Data, Coverage, Buying Opportunity, Company Quality, Backtest.
- Available Options: One generic canonical CSV; versioned broker-specific
  mappings; owner-maintained normalized exports.
- Recommendation: Start with a canonical import bundle, then add a mapping
  profile only after a real redacted header sample is supplied.
- Blocking / Non-Blocking: Blocking real-data normalization, not the acquisition
  boundary foundation.
- Owner: Data Steward and Project Owner
- Status: OPEN
- Resolution: Unresolved.
- Related ADR: ADR-0008

## OQ-0008 — Backtest contract and bias controls

- Question: How are fees, taxes, delistings, corporate actions, survivorship
  bias, point-in-time fundamentals, universe membership, and benchmarks handled?
- Background: Naive backtests overstate performance.
- Why It Matters: Invalid evidence could institutionalize harmful rules.
- Affected Areas: Backtest, Research, Scoring.
- Available Options: Event-sourced point-in-time engine; limited research notebooks; provider engine.
- Recommendation: Require point-in-time and delisting-aware design before claims.
- Blocking / Non-Blocking: Blocking credible Backtest.
- Owner: Research Lead
- Status: OPEN
- Resolution: Unresolved.
- Related ADR: TBD

## OQ-0009 — AI explanation generation

- Question: Which model, evidence projection, citation, confidence, privacy,
  cost, retention, and evaluation policy governs explanations?
- Background: AI is explanation-only but implementation is absent.
- Why It Matters: Narrative can mislead even without direct score mutation.
- Affected Areas: AI, Security, UI, Audit.
- Available Options: No AI; local model; managed model with allowlisted evidence.
- Recommendation: Keep optional; design only after deterministic evidence exists.
- Blocking / Non-Blocking: Non-blocking core system.
- Owner: AI Governance Owner
- Status: OPEN
- Resolution: Unresolved.
- Related ADR: ADR-0003

## OQ-0010 — Operational quality targets

- Question: What accessibility, performance, freshness, build, recovery, test,
  and coverage thresholds define release readiness?
- Background: Quality priorities exist without numeric gates.
- Why It Matters: “Production ready” must be measurable.
- Affected Areas: Quality, UI, Data, Operations.
- Available Options: Risk-tiered targets; uniform targets.
- Recommendation: Define risk-tiered SLOs after production topology is known.
- Blocking / Non-Blocking: Non-blocking documentation; blocking Release.
- Owner: CTO
- Status: OPEN
- Resolution: Unresolved.
- Related ADR: ADR-0006

## OQ-0011 — Missing-data policy by metric

- Question: For each input, does missing/stale/invalid data block scoring, reduce
  coverage, trigger risk, or trigger exclusion?
- Background: Silent zero/false is forbidden; per-rule behavior is undecided.
- Why It Matters: Missingness can bias scores upward or downward.
- Affected Areas: Data, Scoring, Risk, Coverage.
- Available Options: Fail closed; partial score with coverage; metric-specific policy.
- Recommendation: Metric-specific policy with explicit coverage and no hidden imputation.
- Blocking / Non-Blocking: Resolved for Evaluation Formula v1.
- Owner: Chief Investment Architect and Data Steward
- Status: RESOLVED
- Resolution: Required missing inputs make the affected dimension
  `not_calculable`; no zero fill and no score proration are permitted.
- Related ADR: ADR-0012

## OQ-0012 — Industry-specific rules

- Question: Which metrics require sector normalization or separate rules?
- Background: Economics differ across industries.
- Why It Matters: One model can structurally mis-score sectors.
- Affected Areas: Company Quality, Data, Coverage.
- Available Options: Universal model; sector models; common core plus modules.
- Recommendation: Develop sector modules only after evidence-backed research.
- Blocking / Non-Blocking: Resolved for v1 by explicit exclusion of unsupported
  finance sectors; dedicated modules remain future scope.
- Owner: Chief Investment Architect
- Status: RESOLVED
- Resolution: V1 uses the common operating-company model without peer-sector
  normalization and marks unsupported finance sectors not calculable.
- Related ADR: ADR-0012

## OQ-0013 — Banks, insurers, REITs, trading houses, and resource companies

- Question: Do these business models require dedicated models and data contracts?
- Background: FCF, leverage, payout, and valuation meanings differ materially.
- Why It Matters: General corporate metrics may be invalid.
- Affected Areas: Scoring, Data, Coverage.
- Available Options: Exclude initially; dedicated models; partial support labels.
- Recommendation: Explicit coverage states; do not force unsupported metrics.
- Blocking / Non-Blocking: Resolved for v1 scope; dedicated models remain open
  future work.
- Owner: Chief Investment Architect
- Status: RESOLVED
- Resolution: Banks, securities, insurance, and other finance are excluded from
  Company Quality v1. REIT/ETF scope remains governed by OQ-0014.
- Related ADR: ADR-0012

## OQ-0014 — ETF and J-REIT support

- Question: Are ETFs and J-REITs in scope, and under which separate constitutions/models?
- Background: They are not operating companies and cannot share all company rules.
- Why It Matters: Misclassification corrupts quality and risk evaluation.
- Affected Areas: Coverage, Data, Scoring, Portfolio.
- Available Options: Out of scope; separate product modules.
- Recommendation: Out of production scoring until separate requirements are approved.
- Blocking / Non-Blocking: Non-blocking Japanese company MVP.
- Owner: Product Owner
- Status: OPEN
- Resolution: Unresolved.
- Related ADR: TBD

## OQ-0015 — Adjusted EPS and normalized earnings

- Question: How are exceptional items, cyclicality, restatements, accounting
  changes, and management-adjusted figures normalized?
- Background: Reported and sustainable earnings can diverge.
- Why It Matters: Payout, growth, and valuation depend on earnings quality.
- Affected Areas: Data, Derived Metrics, Scoring.
- Available Options: Reported only; deterministic adjustment rules; dual presentation.
- Recommendation: Preserve reported values and separately version adjustments.
- Blocking / Non-Blocking: Blocking relevant production formulas.
- Owner: Accounting Data Steward
- Status: OPEN
- Resolution: Unresolved.
- Related ADR: TBD

## OQ-0016 — Buyback and total shareholder return treatment

- Question: How should buybacks, dilution, and shareholder yield affect quality
  or opportunity without displacing dividend priority?
- Background: Capital return extends beyond cash dividends.
- Why It Matters: Buybacks can create or destroy per-share value.
- Affected Areas: Company Quality, Buying Opportunity, Portfolio.
- Available Options: Quality component; opportunity context; separate metric.
- Recommendation: Research capital-allocation quality before scoring.
- Blocking / Non-Blocking: Non-blocking initial dividend methodology.
- Owner: Chief Investment Architect
- Status: OPEN
- Resolution: Unresolved.
- Related ADR: TBD

## OQ-0017 — FX, tax, and foreign tax credit

- Question: How are FX rates, Japanese tax, account type, withholding, and
  foreign tax credits represented?
- Background: Gross company distributions differ from investor cash receipts.
- Why It Matters: Net income and comparability depend on convention.
- Affected Areas: Portfolio, KPI, Import/Export.
- Available Options: Gross-only core; tax profiles; multiple views.
- Recommendation: Atomic gross cash flows plus optional versioned tax profiles.
- Blocking / Non-Blocking: Blocking accurate net-income KPI.
- Owner: Product Owner with tax review
- Status: OPEN
- Resolution: Unresolved.
- Related ADR: ADR-0005

## OQ-0018 — Concentration and sell/review policy

- Question: What concentration limits, review triggers, dividend-cut response,
  thesis-break rules, and sale principles apply?
- Background: Long holding cannot mean ignoring premise failure.
- Why It Matters: Portfolio risk and realized income depend on action policy.
- Affected Areas: Portfolio, Risk Monitoring, Settings.
- Available Options: Warning-only; configurable policy; mandatory limits.
- Recommendation: Start with transparent warnings; approve sell rules separately.
- Blocking / Non-Blocking: Non-blocking scoring; blocking full Portfolio guidance.
- Owner: Chief Investment Architect
- Status: OPEN
- Resolution: Unresolved.
- Related ADR: TBD

## OQ-0021 — Ranking presentation and Risk treatment in the production UI

- Question: Should the production ranking preserve the constitutional
  600-point Company Quality and 400-point Buying Opportunity scores with an
  optional normalized 0–100 display index, or replace them with a single
  0–100 score that subtracts up to 40 Risk points?
- Background: The owner requested a mobile-first 0–100 ranking composed of
  Dividend Quality, Valuation, Financial Health, Growth, Timing, and a Risk
  deduction on 2025-11-06. The current Investment Constitution requires the
  600/400 dimensions to remain independent and prohibits Risk from changing
  either score.
- Why It Matters: A subtractive Risk score changes the meaning of every rank
  and would amend an immutable investment boundary. A display-only normalized
  index can improve usability without allowing a high score to cancel a
  serious warning.
- Affected Areas: Investment Constitution, Design Bible, Scoring, Risk,
  Ranking, Alerts, Company Detail, Backtest, UI, and migration of v1 results.
- Available Options: Preserve 600/400 and show a normalized display index while
  Risk remains a separate warning/hold gate; formally amend the Constitution
  and migrate to a subtractive 0–100 model; show only the two constitutional
  scores without a normalized index.
- Recommendation: Preserve 600/400. Use `(Company Quality + Buying
  Opportunity) / 10` only as a clearly labeled presentation index after both
  independent scores are calculable. Keep Risk as warnings and an investment
  hold state, never as point subtraction. Apply Hard Exclusion before ranking.
  Use same-company history as the primary valuation basis; sector peers and
  theoretical-value ranges may be separate evidence or a subordinate,
  explicitly versioned Buying Opportunity component.
- Blocking / Non-Blocking: Blocking changes to ranking score semantics and
  production labels; data acquisition and other non-conflicting work can
  continue.
- Owner: Project Owner and Chief Investment Architect
- Status: RESOLVED
- Resolution: The owner approved the recommended compatibility option on
  2025-11-06. Preserve the independent 600/400 scores, add a display-only
  normalized index, keep Risk as warnings and an investment-hold state, and
  keep Hard Exclusion ahead of ranking. `docs/SCORING_V2.md` is normative.
- Related ADR: ADR-0012, ADR-0014

## OQ-0022 — Public real-data hosting authority and trust boundary

- Question: May any J-Quants/EDINET-derived company record be served from a
  public URL, and if so under which written redistribution permission and
  authenticated hosting design?
- Background: GitHub Pages has no secret backend. The verified local profile
  contains licensed Provider output and private holdings that must not enter a
  public artifact.
- Why It Matters: A public ranking without explicit rights can violate provider
  terms; embedding API keys or holdings would be a security failure.
- Affected Areas: Pages, Deployment, Data License Register, CI, Release.
- Available Options: Keep Pages data-empty; obtain written publication rights;
  adopt an authenticated private backend under a new threat model.
- Recommendation: Keep Pages data-empty and operate real ranking locally until
  both rights and architecture are approved.
- Blocking / Non-Blocking: Non-blocking local operation; blocking public
  real-data ranking.
- Owner: Project Owner, Data Steward, Security Owner.
- Status: OPEN.
- Resolution: Unresolved.
- Related ADR: ADR-0007, ADR-0010.
