# ADR-0004 — Company-own-history valuation

- Status: Accepted
- Date: 2025-11-03
- Deciders: Project Owner and Chief Investment Architect

## Context

Valuation norms vary by company, business model, growth, capital intensity, and
market regime. A simple market-average comparison can label a structurally
premium or distressed company incorrectly.

## Decision

Buying Opportunity primarily compares current valuation and yield with the same
company's own versioned historical distributions. Market and sector context may
supplement, but not replace, company-own-history analysis.

## Rationale

The decision preserves company-specific economics and directly answers whether
the current purchase condition is unusual for that company.

## Alternatives

- Market-average only: rejected as structurally insensitive.
- Sector-average only: rejected as insufficiently company-specific.
- Narrative fair value: rejected as non-reproducible without formal rules.

## Consequences

Point-in-time history, structural-break detection, metric availability, and
insufficient-history rules are required. The detailed algorithm remains TBD.

## Risks

Historical ranges can legitimize permanent deterioration or ignore regime
change. Survivorship and stale fundamentals can distort results.

## Reconsideration Conditions

Reconsider weighting only after empirical, point-in-time research. Own-history
comparison remains a constitutional principle unless the Constitution changes.

## Related Requirements

VAL-REQ-001, SCORE-REQ-002, REPRO-REQ-001.

## Related Documents

Investment Constitution, `docs/SCORING.md`, OQ-0003.
