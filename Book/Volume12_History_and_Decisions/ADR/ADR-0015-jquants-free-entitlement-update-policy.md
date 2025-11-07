# ADR-0015: J-Quants Free entitlement update policy

- Status: Accepted
- Date: 2025-11-06
- Deciders: Project Owner, Chief Investment Architect, Chief Software Architect
- Evidence: live, credential-safe endpoint audit

## Context

The configured J-Quants API v2 key can access the listed-company master,
daily OHLC, and financial summary. Live calls deny the cash-dividend and
financial-details endpoints. The effective price entitlement accepts a known
business day and a one-month range inside the delayed period, but rejects a
request extending through the current date and a single request spanning
almost the whole two-year entitlement.

The official J-Quants plan table states that Free provides two years with a
twelve-week delay and five calls per minute. These facts match the live
capability profile. Ignoring either boundary would make every normal update
fail or be throttled.

## Decision

Treat the current runtime entitlement as Free-compatible:

- apply an expected 84-day availability delay;
- retain a two-year acquisition target;
- pace calls at no more than five per minute;
- backfill prices in bounded seven-calendar-day chunks;
- acquire financial history as an entitlement-bounded snapshot during
  bootstrap, then use dated differential requests;
- persist every successful merge so a later run can resume;
- never replace unavailable recent data or Premium-only fields.

When the all-market history is not yet ready, DividendOS may use the official
code-filtered endpoints to bootstrap a bounded batch of companies. The
candidate order is the deterministic positive forecast-dividend-yield screen
from already acquired canonical facts. Each selected company receives its
an endpoint-safe one-year adjusted price range and code-filtered
financial-summary history. The one-year request was accepted in a live audit
and returned more than 200 trading observations; the two-year range was
rejected. This changes acquisition order only; it does not change a score,
eligibility rule, Risk, or Hard Exclusion. Companies without enough evidence
remain not calculable.

The availability date and source timestamp must be shown separately from the
application run date. A provider-plan change is a configuration change backed
by a new live capability audit, not an implicit code assumption.

## Rationale

This policy is the only observed zero-fee path that is both authorized and
repeatable. Small chunks protect rate limits, memory, and interruption
recovery. Explicit delay prevents stale data from being presented as current.

## Alternatives

- Query the current date and retry: rejected because the entitlement
  consistently returns HTTP 400.
- Fetch the full two-year all-market price history in one request: rejected
  because the live endpoint rejects the broad range and the result is too large
  for a safe resumable update.
- Scrape a public finance website for current quotes: rejected without an
  accepted source-specific license and robots/terms review.
- Require a paid plan: rejected because the owner requires zero-recurring-fee
  operation.

## Consequences

The first formal ranking remains unavailable until enough point-in-time
history and Hard Exclusion evidence have been accumulated. The UI must say so.
The dedicated cash-dividend endpoint and detailed financial statements remain
unavailable; EDINET normalization and approved source augmentation are still
required for full coverage.

## Reconsideration Conditions

Re-audit when the dashboard plan changes, endpoint behavior changes, a licensed
zero-fee source is accepted, or the owner authorizes a paid entitlement.

## Related Documents

- `docs/operations/API_CAPABILITY_AUDIT_2025-11-06.md`
- `config/data_update.json`
- ADR-0013, ADR-0014
