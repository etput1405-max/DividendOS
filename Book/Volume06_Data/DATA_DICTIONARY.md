# Data Dictionary

Status: Evaluation v1 operational schema  
Owner: Data Steward

## Canonical dataset

Schema version: `0.3.0`

| Entity | Meaning |
|---|---|
| `Company` | Point-in-time security identity, market, sector, provenance |
| `PriceHistory` | Currency-specific adjusted daily price observations |
| `DividendHistory` | Actual/forecast dividend events with status and provenance |
| `FinancialStatement` | Filing/disclosure-time statement facts, scope, correction state |
| `CorporateAction` | Split, consolidation, delisting, and other dated action evidence |

Every source must be normalized before analysis. Provider field names are not
domain fields.

## Private browser read model

| Field | Meaning |
|---|---|
| `source` | `private-real` |
| `as_of` | Evaluation date |
| `rule_version` | Evaluation Formula version |
| `ranking_status` | Formal ranking execution state |
| `evaluated_count` / `eligible_count` | Coverage counts |
| `data_quality` | Warning count and code summary |
| `companies` | Real company display records |

Company display records contain identity, sector, price and date, annual
dividend and basis, two independent score results, Risk warnings, Hard
Exclusion states, eligibility reason, freshness, and Provider identifiers.
Unavailable values are JSON `null`, never synthetic zero.

## Public status model

`data/application-status.json` has source `public-methodology-only` and an empty
`companies` array. It cannot claim private evaluations.

## Score audit

Each score result records status, total, maximum, metric-level raw values,
points, reasons, history range, and observation count. See
`docs/SCORING_V1.md`.

## Open data questions

EDINET XBRL concept mapping, dividend events, corporate actions, broker headers,
retention policy, qualitative evidence expiry, and dedicated financial/REIT
models remain incomplete.
