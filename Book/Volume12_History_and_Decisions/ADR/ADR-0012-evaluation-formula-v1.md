# ADR-0012: Evaluation formula v1

- Status: Accepted
- Date: 2025-11-05
- Owner approval: explicit
- Related: ADR-0003, ADR-0004, ADR-0005

## Context

Formal scoring, Risk, and Hard Exclusion rules were previously unapproved, so
production ranking was correctly blocked. The project owner has authorized the
architecture team to define and implement a reproducible v1 using official
specifications, project principles, financial practice, and recorded expert
assumptions.

## Decision

Adopt `docs/SCORING_V1.md` and configuration rule version
`dividendos-evaluation-v1.0.0`.

The model is strict about missing data, point-in-time disclosure, score
separation, Risk independence, and Hard Exclusion priority. General operating
companies are the v1 scope. Financial companies and fund-like instruments are
unsupported rather than forced into inappropriate metrics.

## Reasons

- A transparent deterministic baseline is safer than indefinite placeholders.
- Strict `not_calculable` results avoid hidden imputation.
- Own-history percentiles satisfy the investment philosophy without
  cross-company valuation ranking.
- Point-in-time selection prevents use of a financial statement before
  disclosure.
- Specialized financial sectors require materially different economics.

## Alternatives rejected

- Equal-weight arbitrary indicators: insufficient domain meaning.
- Cross-sectional percentiles: violate company-own-history valuation.
- Missing-as-zero: confuses data quality with business quality.
- Prorating missing weights: can overstate incomplete companies.
- AI-selected scores: violates the Constitution.
- One universal model for banks/insurers/REITs: financially invalid.

## Consequences

Production ranking can run only when canonical evidence satisfies v1. The
current API history may leave many or all companies not calculable until enough
point-in-time data is acquired. That is an honest operational constraint, not a
reason to fabricate output.

## Confidence and future review

Confidence is medium. Thresholds are expert-policy assumptions and require
point-in-time empirical validation. Changes require a new version; v1 historical
results remain reproducible.

