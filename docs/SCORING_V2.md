# DividendOS Evaluation Formula v2

Status: **Approved**  
Rule version: `dividendos-evaluation-v2.0.0`  
Approved: 2025-11-06  
Owner: Project Owner and Chief Investment Architect  

## 1. Purpose and constitutional boundaries

V2 ranks durable dividend-growing Japanese operating companies when their own
valuation history and current price indicate an attractive buying opportunity.
It does not predict prices or guarantee returns.

The following boundaries are unchanged:

- Company Quality is price-free, independent, and capped at 600.
- Buying Opportunity does not read Company Quality and is capped at 400.
- Risk produces warnings and an investment state; it never changes a score.
- Hard Exclusion is evaluated before ranking and outranks every score.
- AI may explain stored evidence but cannot create facts or decision fields.
- Missing facts remain missing. No zero fill, synthetic value, or hidden
  prorating is allowed.

## 2. Evaluation order

For a requested `as_of` date:

1. select only records disclosed or effective no later than `as_of`;
2. resolve provider revisions by disclosure time and source record identity;
3. evaluate every Hard Exclusion;
4. calculate Company Quality from price-free financial and dividend facts;
5. calculate Buying Opportunity from price, point-in-time financial facts, and
   the same company's earlier valuation history;
6. calculate Risk warnings without mutating either score;
7. determine ranking eligibility and investment state;
8. calculate the optional 0–100 Investment Priority Index for presentation.

A company is ranking-eligible when no Hard Exclusion is confirmed and both
constitutional scores are complete or meet the approved provisional-coverage
floor. Unresolved checks remain visible as `要確認`; they are not proof of safety.

## 3. Company Quality — 600 points

At least three full-year observations spanning at least two years are required.
Five years are preferred and the actual period is displayed.

### 3.1 Dividend Quality — 277 points

| Metric | Points | Deterministic mapping |
|---|---:|---|
| Consecutive positive annual dividends | 60 | Linear: 0 years = 0; 5 years = full |
| Dividend CAGR | 45 | Linear: -5% = 0; +8% = full; winsorized to -50%/+50% |
| Non-cut observation ratio | 50 | Linear: 70% = 0; 100% = full |
| Earnings payout ratio | 45 | Full at 20–65%; zero at 0% or 100% |
| FCF payout ratio | 45 | Full at 20–70%; zero at 0% or 120% |
| Forecast payout ratio | 32 | Full at 20–65%; zero at 0% or 100% |

Ordinary and special dividends must be separately identified before a
DividendHistory event is used as ordinary recurring income. Until the source
provides that classification, annual financial-summary dividends are displayed
as unclassified and the limitation is reported.

### 3.2 Financial Health — 185 points

| Metric | Points | Deterministic mapping |
|---|---:|---|
| ROE | 25 | Linear: 0% = 0; 15% = full |
| Operating margin | 20 | Linear: 0% = 0; 20% = full |
| Net margin | 15 | Linear: 0% = 0; 10% = full |
| Positive EPS observation ratio | 15 | Linear: 60% = 0; 100% = full |
| Positive operating-CF observation ratio | 25 | Linear: 60% = 0; 100% = full |
| FCF margin | 25 | Linear: -5% = 0; 10% = full |
| Operating CF / net income | 20 | Linear: 0.5 = 0; 1.2 = full |
| Equity ratio | 30 | Linear: 20% = 0; 60% = full |
| Cash / total assets | 10 | Linear: 0% = 0; 20% = full |

### 3.3 Growth — 138 points

| Metric | Points | Deterministic mapping |
|---|---:|---|
| EPS CAGR | 45 | Linear: -5% = 0; +8% = full |
| Revenue CAGR | 28 | Linear: -3% = 0; +5% = full |
| Operating-income CAGR | 35 | Linear: -5% = 0; +8% = full |
| Operating-CF CAGR | 30 | Linear: -5% = 0; +8% = full |

All CAGR inputs use the first and last qualifying full-year observations.
Non-positive endpoints make that CAGR unavailable rather than fabricated.

## 4. Buying Opportunity — 400 points

At least 200 valid trading observations and three distinct point-in-time
financial disclosures are required. Five years of history is preferred.

### 4.1 Valuation versus own history — 286 points

| Metric | Points | Mapping |
|---|---:|---|
| P/E own-history percentile | 80 | Lower is better |
| P/B own-history percentile | 55 | Lower is better |
| Dividend-yield own-history percentile | 80 | Higher is better |
| FCF-yield own-history percentile | 45 | Higher is better |
| Standard fair-value margin of safety | 26 | Linear: 0% = 0; 30% = full |

Percentiles use only prior observations for the same company. With at least 200
values, the comparison sample and current value are winsorized at the empirical
5th and 95th percentiles. Sector peers may be displayed as separately sourced
context, but never replace or silently alter the own-history score.

### 4.2 Price timing — 114 points

| Metric | Points | Mapping |
|---|---:|---|
| Drawdown from 52-week high | 44 | Linear: 0% = 0; -25% = full |
| Deviation from 200-day moving average | 35 | Full at -20% to -5%; zero at -40% or +15% |
| Deviation from 50-day moving average | 20 | Full at -15% to -3%; zero at -35% or +15% |
| RSI(14) | 15 | Full at 30–45; zero at 15 or 70 |

Timing cannot make a falling company safe. Deteriorating dividends, earnings,
cash flow, financial position, or verified events are represented by Risk or
Hard Exclusion and remain visible beside the timing score.

## 5. Fair-value range and buying reference prices

V2 calculates independent implied values from the same company's historical:

- median P/E multiplied by current point-in-time EPS;
- median P/B multiplied by current point-in-time BPS;
- current recurring annual dividend divided by median dividend yield;
- current FCF per share divided by median FCF yield.

Only positive, calculable methods are used and at least two methods are
required. The range is:

- conservative value: 25th percentile of method values;
- standard value: median of method values;
- optimistic value: 75th percentile of method values.

Quantiles use deterministic linear interpolation between sorted observations.
The displayed margin of safety is
`(standard value - current price) / standard value`.

The buy reference is the conservative value. The strong-buy reference is the
conservative value multiplied by `0.85`. These are screening references, not
price forecasts or instructions. Both multipliers live in configuration.

## 6. Investment Priority Index — display-only 0–100

When both scores are calculable:

`priority_index = (company_quality + buying_opportunity) / 10`

The result is rounded half-up to one decimal. It is not a third scoring engine
and cannot be calculated from partial scores.

| Index | Label |
|---:|---|
| 90–100 | 最優先検討 |
| 80–89.9 | 買い候補 |
| 70–79.9 | 監視候補 |
| 60–69.9 | 様子見 |
| 40–59.9 | 投資根拠が弱い |
| 0–39.9 | 除外候補 |

The UI always shows the 600-point and 400-point scores beside the index.

## 7. Risk, Hard Exclusion, and investment state

Risk warnings are versioned evidence records. `critical` or `high` warnings
set the presentation state to `investment_hold` without changing any score.
Medium and low warnings remain visible. No detected warning means
`none_detected`; it never proves that no risk exists.

Hard Exclusion states are `triggered`, `not_triggered`, or `unknown`. Only a
traceable `triggered` result is ranking-ineligible. Unknown evidence is never
silently treated as safe; it produces the `要確認` state and lists every
unresolved item.

## 8. Ranking and tie-breaks

Eligible companies sort by:

1. Investment Priority Index descending;
2. Company Quality descending;
3. Buying Opportunity descending;
4. latest price date descending;
5. latest financial disclosure timestamp descending;
6. security code ascending.

Risk never participates as a numerical tie-break. A high/critical warning is
shown as investment hold even if the numerical rank is high.

### 8.1 Decision states in one ranking

The production UI uses one ranking and distinguishes `投資候補`, `条件付き候補`,
`要確認`, `投資保留`, and `除外`. Confirmed Hard Exclusion is the only pre-rank
removal. Confirmed high/critical Risk takes the `投資保留` label without score
subtraction. Unknown Hard Exclusion checks take `要確認`. Provisional coverage
without unresolved exclusion takes `条件付き候補`.

## 9. Alerts

The deterministic initial in-app alert rules are:

- Priority Index crosses or remains at least 80;
- current price is at or below the buy reference;
- current price is at or below the strong-buy reference;
- dividend yield is at or above the company's historical 90th percentile;
- standard fair-value margin of safety is at least 20%;
- a new high or critical Risk warning appears.

Alert identity is based on rule version, company, rule, and occurrence state.
Acknowledgement does not mutate evaluation data. External notification remains
an adapter extension and is not required for local operation.

## 10. Missing data, scope, and confidence

- A missing metric remains missing and is never assigned zero. A dimension may
  be marked `provisional` when available metric weight is at least 65% of
  Company Quality or 70% of Buying Opportunity. Its displayed provisional
  score is `available points / available maximum * dimension maximum`.
- Below the coverage floor, the dimension and Priority Index are
  `not_calculable`.
- Data confidence is available metric weight divided by 1,000 and is displayed
  with the unresolved metric list.
- A missing fair-value method is omitted; fewer than two valid methods makes
  the range unavailable.
- A missing or stale source is shown with provider, basis date, retrieved time,
  and reason.
- Banks, securities companies, insurers, funds, ETFs, ETNs, REITs, foreign
  stocks, and other unsupported instruments do not use the general operating
  company formula.
- No score is published from a corrupt company name, impossible price, invalid
  unit, unresolved split adjustment, or stale-as-current substitution.

## 11. Point-in-time and bias controls

J-Quants unadjusted OHLC is used with contemporaneous per-share financial facts.
Retroactively adjusted price records are not used because their share basis may
include a corporate action that was not effective or known at the evaluation
date. For the Free profile, J-Quants points later than `as_of - 84 days` are
excluded and the resulting basis date and lag are displayed. See ADR-0019.

Every calculation uses records whose disclosure/effective time is no later than
the evaluation time. Corrections supersede earlier records only from the
correction disclosure time. Backtests must use historical universe membership,
delisted instruments, corporate actions, and the versioned rules then available.
V2 implementation does not make a backtest valid until that separate contract
and required data are complete.

## 12. Evidence and assumptions

Confirmed facts come from official provider contracts and live capability
audits. Thresholds, weights, the 15% strong-buy margin, and label bands are
owner-approved expert policy assumptions. Confidence is medium until validated
with a bias-controlled point-in-time backtest. Any change creates a new rule
version; v1 and v2 artifacts remain reproducible.
