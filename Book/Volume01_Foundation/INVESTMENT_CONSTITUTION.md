---
document_id: CONST-001
title: DividendOS Investment Constitution
version: 1.0
status: Stable
knowledge_quality_level: Stable
owner: Chief Investment Architect
author: DividendOS Architecture
created: 2025-11-03
last_updated: 2025-11-03
review_required: true
review_date: 2026-11-03
approval_status: Approved
confidence_level: High
supersedes: null
superseded_by: null
related_adrs: [ADR-0001, ADR-0003, ADR-0004, ADR-0005]
related_requirements: [BUS-REQ-001, INV-REQ-001, INV-REQ-002, KPI-REQ-001]
related_specifications: [DIVIDENDOS-DESIGN-BIBLE]
---

# DividendOS Investment Constitution

## Purpose

DividendOS exists to help a long-term dividend investor acquire durable,
dividend-growing businesses at attractive prices, hold them while the
investment premise remains valid, and compound annual dividend income through
business growth, new contributions, and dividend reinvestment.

It is not a price-prediction product, frequent-trading system, yield-chasing
ranking, or AI stock picker.

## Long-term objectives

DividendOS supports, but does not guarantee:

- building investment assets on the scale of JPY 100 million;
- pursuing annual dividend income of JPY 10 million;
- creating dividend income that comfortably exceeds living expenses;
- exploring long-term Yield on Cost progression toward 10%, 15%, and 20%;
- accelerating dividend-income compounding through reinvestment.

These are directional life goals, not forecasts, promises, acceptance criteria,
or claims that any security will achieve them.

## Investment philosophy

### Good company and good price are different questions

A good company can be too expensive. A cheap company can be low quality.
Company Quality and Buying Opportunity therefore remain independent in data,
rules, configuration, tests, and presentation.

### Sustainable income over headline yield

High current yield alone is insufficient. Dividend continuity and growth must
be supported by earnings, free cash flow, payout capacity, financial strength,
competitive position, and long-term business survival.

### Buy businesses, respect price

DividendOS evaluates businesses rather than price stories, while recognizing
that purchase price materially affects yield, margin of safety, and long-term
return. Buying Opportunity is judged primarily against the same company's
historical valuation, not a simplistic market-average comparison.

### Hold for compounding, not inertia

Long holding periods and dividend reinvestment are the baseline. Excessive
trading is discouraged. Long-term holding does not justify ignoring a broken
investment premise, dividend elimination, severe accounting issue, or threat to
enterprise survival.

### Dividend cuts matter

A price decline is not itself the central risk. Dividend cuts, elimination,
deteriorating coverage, damaged enterprise value, and loss of compounding
capacity are primary concerns. Risk warnings remain visible and Hard Exclusion
takes priority.

### Comprehensive buying context

No single indicator determines a buying opportunity. DividendOS must preserve
the distinction among quality, income durability, growth, financial strength,
competitive power, valuation, self-history, market context, risk, and exclusion.

## Immutable investment boundaries

- Company Quality is capped at 600 and excludes current price/valuation inputs.
- Buying Opportunity is capped at 400 and excludes Company Quality inputs.
- Risk Engine only warns and never changes a score.
- Hard Exclusion is evaluated before eligibility and outranks every score.
- AI explains evidence and never determines an investment decision field.
- Annual dividend income is the primary KPI.
- Deterministic rules and evidence replace emotion and narrative.

## Scope

This Constitution governs the purpose and investment philosophy of DividendOS.
It does not define component weights, formulas, data providers, tax treatment,
sell rules, or asset-class-specific models. Those require lower-level
specifications and remain Open Questions where undecided.

## Change conditions

This Constitution may change only when:

1. the project owner's life objectives or investment philosophy materially change;
2. reliable long-term evidence demonstrates that a principle defeats the stated
   purpose;
3. applicable law, market structure, or fiduciary/safety considerations require
   revision.

A change requires explicit owner approval, a dedicated ADR, Decision Log entry,
version increment, impact analysis, migration plan, and updates to all affected
requirements and traceability records. Technical convenience is never a valid
reason to change investment philosophy.

## Risks and limitations

Dividend income, asset growth, and Yield on Cost are uncertain. Companies can
cut dividends or fail. Historical valuation may not represent future fair
value. Data can be incomplete or wrong. DividendOS supports disciplined
analysis; it does not guarantee outcomes or replace investor responsibility.

## Open Questions

Specific calculation conventions and asset-class policies are maintained in
`Book/OPEN_QUESTIONS.md`; they do not weaken these constitutional principles.
