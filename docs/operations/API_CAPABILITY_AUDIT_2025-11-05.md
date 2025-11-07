# API Capability Audit — 2025-11-05

- Status: Verified effective capability profile
- Environment: project owner's Windows user environment
- Secret handling: credential presence was checked; values were never printed,
  persisted in project files, or included in requests as URL parameters

## Important distinction

The J-Quants API responses do not expose the account's named commercial plan.
The account dashboard remains authoritative for the contract name. DividendOS
therefore records effective endpoint capabilities from live calls and does not
infer a named plan from marketing tables.

The effective profile does not exactly match a currently published named plan.
This may be a trial, transitional, or account-specific entitlement. Confidence
in the endpoint results is high; confidence in a plan-name inference is low.

## J-Quants API v2 results

| Capability probe | Result | Evidence recorded |
|---|---:|---|
| Listed-company master | HTTP 200 | 4,451 records |
| Daily price, 2025-11-04 | HTTP 200 | 4,418 records |
| Daily price, 2024-11-05 | HTTP 200 | 4,396 records |
| Daily price, 2024-01-04 | HTTP 400 | unavailable |
| Daily price, 2023-11-06 | HTTP 400 | unavailable |
| Daily price, 2022-11-07 | HTTP 400 | unavailable |
| Daily price, 2021-11-05 | HTTP 400 | unavailable |
| Financial summary, 2025-11-04 | HTTP 200 | 90 records |
| Trading calendar | HTTP 200 | Light-or-higher endpoint available |
| Bulk list | HTTP 403 | unavailable |
| Short-sale ratio | HTTP 403 | Standard endpoint unavailable |
| Dividend endpoint | HTTP 403 | Premium endpoint unavailable |

One later call returned HTTP 429 after repeated audit probes. The production
adapter must therefore throttle, retry boundedly, and persist progress.

Observed price access is current rather than twelve-week delayed. The tested
historical boundary is at least one year but less than approximately twenty-two
months. The exact earliest day remains capability-discovered at runtime and
must not be replaced by a published plan assumption.

## Verified J-Quants fields

Master fields include `Date`, `Code`, `CoName`, `S17`, `S17Nm`, `S33`,
`S33Nm`, `Mkt`, and `MktNm`.

Daily price fields include unadjusted and adjusted OHLC, adjustment factor, and
volume. DividendOS uses `AdjO`, `AdjH`, `AdjL`, `AdjC`, and `AdjVo` for the
canonical adjusted history and preserves source provenance.

Financial summary fields include disclosure date/time/number, document and
period type, current period/fiscal-year dates, consolidated and
non-consolidated summary values, cash-flow values, shares, actual and forecast
annual dividend values, payout ratios, and restatement/accounting-change flags.
Only fields defined by the official specification are normalized.

## EDINET API v2 results

| Capability probe | Result | Evidence recorded |
|---|---:|---|
| Document list, 2025-11-05 | HTTP 200 | 236 records |

The API key is accepted. The current adapter acquires filing metadata and does
not yet claim arbitrary XBRL concept normalization.

## Operational consequence

The current account is sufficient for current master, price, financial-summary,
and calendar updates. It is not sufficient by itself for a long-horizon
company-own-history valuation or a dedicated dividend-event history.
DividendOS must expose the shorter actual horizon and calculate only where the
approved v1 minimum evidence is present.

