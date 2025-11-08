# ADR-0011: Optional private J-Quants provider

- Status: Accepted operational baseline
- Date: 2025-11-05
- Owners: Chief Data Architect, Chief Software Architect
- Related: ADR-0007, ADR-0008, ADR-0009

## Context

The project owner configured J-Quants API v2 and EDINET API credentials to
reduce recurring manual CSV work. Live, credential-redacted checks verified
J-Quants listed-company master, current daily price, and financial-summary
access. The plan-dependent dividend endpoint returned HTTP 403.

DividendOS must remain provider-replaceable, must not expose private licensed
data through GitHub Pages, and must not fabricate unavailable data. Formal
Company Quality, Buying Opportunity, Risk, and Hard Exclusion rules remain
unapproved.

## Decision

Add J-Quants as an optional private `DataProvider`:

1. API-key authentication comes only from `JQUANTS_API_KEY`.
2. Acquisition returns raw `ProviderSnapshot` batches.
3. A dedicated `JQuantsNormalizer` maps only verified, unambiguous fields into
   `Company`, `PriceHistory`, and `FinancialStatement`.
4. Adjusted OHLC and volume fields are used for canonical price history and are
   identified by source provenance.
5. Dividend history is not inferred from financial-summary forecast fields.
   Unavailable dividend API access is represented by an unsupported notice.
6. Dataset failures remain visible and never trigger synthetic fallback.
7. All provider and canonical outputs remain under `data/private`.
8. Analysis continues to depend only on canonical schemas. Production ranking
   remains blocked until formal rule versions and engines are approved.

The standard-library HTTP implementation is the runtime baseline so a user does
not need to install the provider SDK. The official open-source client remains
the API-contract reference and injected-client compatibility is retained for
tests.

## Alternatives

### Require the official Python client

Rejected as the runtime baseline because it adds pandas, requests, and related
dependencies to a local application that otherwise uses the standard library.
It remains a valid reference implementation.

### Send the API key to the browser

Rejected because browser code and public static assets cannot protect the key
or enforce the private data boundary.

### Infer dividends from financial-summary fields

Rejected because forecast/actual semantics, event dates, special dividends,
and revision handling are not approved. This would create false operational
data.

### Continue with manual CSV only

Retained as a fallback, but rejected as the only path because it does not meet
the owner's objective of minimizing routine manual updates.

## Consequences

- Master, adjusted daily price, and summary financial acquisition can run
  automatically on the owner's machine.
- Dividend, corporate-action, and detailed-statement coverage remain explicit
  gaps unless another approved source supplies them.
- Real data cannot be embedded in the public Pages artifact.
- A local Python runtime and scheduled local execution are still required for
  automatic private updates.
- Formal scores and ranking are not made production-ready by this decision.

## Future change conditions

Revisit this decision if provider terms change, a lawful provider with better
coverage is selected, the owner approves a private backend, or an approved
dividend/financial normalization specification is adopted.
