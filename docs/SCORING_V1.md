# DividendOS Evaluation Formula v1

- Rule version: `dividendos-evaluation-v1.0.0`
- Status: Approved by project owner on 2025-11-05
- Scope: ordinary non-financial operating companies
- Confidence: medium; deterministic production baseline requiring empirical
  validation and later versioned refinement

## Purpose and invariants

The formula supports long-term dividend investment decisions. It does not
predict short-term prices.

Decision order is fixed:

1. evaluate every Hard Exclusion;
2. stop eligibility when any exclusion is triggered or required evidence is
   unknown;
3. calculate Company Quality independently from price;
4. calculate Buying Opportunity independently from Company Quality;
5. calculate Risk warnings without changing either score;
6. rank eligible and fully calculable companies.

AI may explain the recorded result but cannot alter it.

## Point-in-time contract

For evaluation date `T`:

- prices must have `date <= T`;
- financial statements must have `disclosed_at <= T`;
- a statement is not available before its disclosure timestamp;
- later corrections supersede an earlier record only from the correction's
  disclosure timestamp onward;
- consolidated and non-consolidated facts are never mixed within one statement;
- historical valuation uses the latest statement known on each historical
  price date;
- current-company master membership is not treated as historical universe
  membership in a backtest;
- backtest release remains blocked until delisted securities and point-in-time
  universe membership are available.

These rules prevent look-ahead. They do not by themselves solve survivorship
bias; production backtest claims remain prohibited.

## Supported company scope

v1 supports general operating companies. Banks (`S33=7050`), securities and
commodity futures (`7100`), insurance (`7150`), other finance (`7200`), and
REIT/fund instruments are `unsupported_model`, not low quality. They receive no
score and are absent from ranking until a specialized version is approved.

No cross-company or sector-relative percentile affects either score in v1.

## Numeric rules

All decimal calculations use decimal arithmetic. Each raw metric is winsorized
to the bounds declared in `config/scoring.json`, then mapped linearly. A higher
metric receives:

`weight × clamp((x - zero) / (full - zero), 0, 1)`

A lower-is-better metric reverses the numerator. A band metric receives full
credit inside its preferred range and decreases linearly to zero at its outer
bounds. Component and total values are rounded to two decimals using
round-half-up.

No missing metric becomes zero. Every v1 metric is required. If a required
metric is missing, invalid, stale, or unsupported, that dimension is
`not_calculable`, its total is `null`, and the missing reason is recorded.

## Company Quality — 600 points

Company Quality never reads a price.

| Component | Metric | Points | Full-credit reference |
|---|---|---:|---|
| Dividend resilience | consecutive non-zero annual dividends | 60 | 5 years |
| Dividend resilience | annual dividend CAGR | 40 | 8% or more |
| Dividend resilience | years without a cut | 40 | 100% |
| Dividend resilience | latest payout ratio | 40 | 20%–65% |
| Profitability | ROE | 60 | 15% or more |
| Profitability | operating margin | 50 | 20% or more |
| Profitability | net margin | 20 | 10% or more |
| Profitability | positive EPS-year ratio | 20 | 100% |
| Cash generation | positive operating-CF ratio | 30 | 100% |
| Cash generation | FCF margin | 30 | 10% or more |
| Cash generation | operating CF / net income | 30 | 1.2 or more |
| Balance sheet | equity ratio | 70 | 60% or more |
| Balance sheet | cash and equivalents / assets | 30 | 20% or more |
| Growth | EPS CAGR | 35 | 8% or more |
| Growth | sales CAGR | 25 | 5% or more |
| Growth | operating-income CAGR | 20 | 8% or more |

Required history is at least three full-year observations spanning at least two
years. Five years is the target. CAGR is not calculated across non-positive
start/end values. Annual dividend uses the official annual-result field; a
forecast is used only for current income context, not historical quality.

## Buying Opportunity — 400 points

Buying Opportunity does not read the Company Quality result.

| Metric versus the company's own point-in-time history | Points | Better direction |
|---|---:|---|
| P/E | 140 | lower positive ratio |
| P/B | 100 | lower positive ratio |
| forecast dividend yield | 120 | higher |
| FCF yield | 40 | higher |

For each metric, the score fraction is the empirical percentile of the current
value against the company's own prior daily point-in-time observations. Ties
receive the midpoint rank. Invalid denominators and non-positive P/E/P/B are
omitted, not clipped into attractiveness.

At least 200 valid trading-day observations and three distinct financial
disclosures are required. The preferred window is five years. A window shorter
than three years is labeled `limited_history` but remains calculable when the
minimum observations exist; the UI must show the actual start/end and count.
The 5th/95th percentile winsorization is applied only when at least 200 values
exist.

The effective account may not currently supply enough history. In that case the
score is `null`; it is never replaced by a market comparison or sample value.

## Hard Exclusion v1

Each rule has `triggered`, `not_triggered`, or `unknown`. Unknown required rules
make the company ineligible rather than silently safe.

- `planned_zero_dividend`: latest annual company forecast is exactly zero.
- `planned_delisting`: verified exchange/issuer/EDINET evidence.
- `going_concern_uncertainty`: verified filing/audit evidence.
- `serious_accounting_fraud`: verified regulator/company evidence.
- `serious_accounting_problem`: adverse/disclaimer audit opinion or material
  verified accounting issue.
- `extreme_financial_deterioration`: non-positive equity or equity ratio at or
  below zero in the latest applicable statement.

Qualitative evidence must include source URL/document ID, publication time,
retrieval time, and reviewer/rule identity. Absence of a scraped news match is
not evidence of `not_triggered`.

## Risk Engine v1

Risk produces warnings only:

- payout ratio above 100%;
- dividend cut of 20% or more;
- equity ratio below 20%;
- negative operating cash flow in two consecutive full years;
- net-income decline of 30% or more;
- price older than seven calendar days;
- financial disclosure older than 450 calendar days;
- correction/restatement indicator;
- limited valuation history.

Severity and evidence are emitted. No risk warning changes, caps, or subtracts
from a score.

## Ranking

Only records with all required Hard Exclusions resolved as not triggered and
both scores calculable enter the ranking.

Order:

1. arithmetic total descending;
2. Company Quality descending;
3. Buying Opportunity descending;
4. latest price date descending;
5. latest financial disclosure timestamp descending;
6. security code ascending.

The arithmetic total is presentation only and never merges the two dimensions.

## Known limitations and change protocol

- v1 thresholds are expert-policy assumptions, not empirical proof of excess
  returns.
- financial-sector and REIT models are absent by design.
- short history reduces valuation regime coverage.
- qualitative exclusions require verified evidence.
- backtesting must not be claimed until survivorship and delisting data exist.

Any threshold, weight, missing-data rule, supported sector, or tie-break change
requires a new rule version, ADR/Decision Log entry, migration note, and tests.

