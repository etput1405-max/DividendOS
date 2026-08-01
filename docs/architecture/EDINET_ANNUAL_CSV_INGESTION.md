# EDINET Annual CSV Ingestion

- Status: Approved
- Version: 1.0
- Date: 2025-11-06
- Related ADR: ADR-0016

## Verified official contract

Live calls against EDINET API v2 confirmed:

- document lists are obtained from `documents.json` with `type=2`;
- annual securities reports use `docTypeCode=120`;
- `csvFlag=1` identifies an available CSV conversion;
- a type-5 document download is a ZIP archive;
- the annual report file name contains `jpcrp030000-asr`;
- the file is UTF-16, tab-delimited, and has these nine columns:
  element ID, label, context ID, relative year, consolidation classification,
  period/instant, unit ID, unit label, and value.

The API key is process-local and must not enter URLs in logs, reports,
canonical data, exceptions, browser storage, ZIP releases, or commits.

## Provider output

`EDINETProvider` returns:

- `edinet_documents`: filing metadata for audited filing dates;
- `edinet_annual_reports`: annual-report records containing filing metadata
  and the decoded annual CSV text.

Acquisition does not create scores or investment conclusions.

## Approved concept mapping v1

The initial mapping uses exact element IDs.

| EDINET concept | Canonical fact |
|---|---|
| `NetSalesSummaryOfBusinessResults` | `revenue` |
| `ProfitLossAttributableToOwnersOfParentSummaryOfBusinessResults` | `net_income` |
| `NetIncomeLossSummaryOfBusinessResults` | `net_income` for non-consolidated context only |
| `TotalAssetsSummaryOfBusinessResults` | `total_assets` |
| `NetAssetsSummaryOfBusinessResults` | `net_assets` |
| `NetAssetsPerShareSummaryOfBusinessResults` | `bps` |
| `BasicEarningsLossPerShareSummaryOfBusinessResults` | `eps` |
| `EquityToAssetRatioSummaryOfBusinessResults` | `equity_ratio` |
| `RateOfReturnOnEquitySummaryOfBusinessResults` | `roe` |
| `NetCashProvidedByUsedInOperatingActivitiesSummaryOfBusinessResults` | `operating_cash_flow` |
| `NetCashProvidedByUsedInInvestingActivitiesSummaryOfBusinessResults` | `investing_cash_flow` |
| `CashAndCashEquivalentsSummaryOfBusinessResults` | `cash_and_equivalents` |
| `DividendPaidPerShareSummaryOfBusinessResults` | `dividend_per_share_annual` |
| `PayoutRatioSummaryOfBusinessResults` | `payout_ratio_annual` |

Current and prior detailed statement contexts may also add exact
`jppfs_cor` facts such as operating income. An ordinary-income concept must
not be substituted for operating income.

## Context and date rules

- `CurrentYearDuration` and `CurrentYearInstant` map to `periodEnd`.
- `Prior1Year` through `Prior4Year` map to the same fiscal month/day in prior
  years, clamped to the last valid day when necessary.
- `_NonConsolidatedMember` maps to `non_consolidated`.
- A summary context without that member maps to `consolidated` when the filing
  contains consolidated statements, otherwise `non_consolidated`.
- Segment, row, shareholder, and other member contexts are not accepted as
  company totals.
- The original `submitDateTime` is `disclosed_at`; no fact is available before
  that timestamp.

## Missing and invalid values

Blank values and EDINET missing markers such as `－`, `―`, and `-` are
`DataState.MISSING`. They are not zero. Values with an unexpected unit,
malformed context, invalid decimal, or impossible period create a warning and
are not scored.

## Going-concern evidence

The exact notes concepts
`NotesUncertaintiesOfEntitysAbilityToContinueAsGoingConcern...TextBlock`
are retained as structured evidence. A boilerplate mention in an auditor
responsibility paragraph does not trigger an exclusion. “No applicable
matter” wording is distinct from a disclosed material uncertainty.

This ingestion alone does not prove the absence of planned delisting, serious
fraud, or every current accounting problem. Those Hard Exclusion rules remain
unknown until an approved primary evidence feed records a decision.

## Backfill and normal updates

Normal updates inspect recent filing dates. Historical backfill uses bounded
date windows and a maximum document count. Existing EDINET disclosure IDs are
skipped. Backfill priority is an acquisition optimization only and never
changes Company Quality, Buying Opportunity, Risk, or Hard Exclusion logic.
The same canonical candidate order may be used by J-Quants code-filtered
history bootstrap so price, financial-summary, and filing evidence converge
for the research universe before lower-priority coverage is expanded.

## Acceptance tests

- exact concept and context mapping;
- UTF-16 tab-delimited archive parsing;
- missing marker handling;
- consolidated/non-consolidated separation;
- leap-day period derivation;
- correction/disclosure provenance;
- dedicated going-concern note handling;
- malformed archive and oversized payload warnings;
- repeated input produces identical canonical facts.
