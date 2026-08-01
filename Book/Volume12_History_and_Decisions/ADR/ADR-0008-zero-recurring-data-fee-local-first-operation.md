# ADR-0008 - Zero-recurring-data-fee local-first operation

- Status: Accepted baseline
- Date: 2025-11-04
- Deciders: Project Owner, Chief Data Architect, Chief Software Architect
- Supersedes: The paid-plan recommendation in DL-0016 for the current operating target

## Context

DividendOS requires long historical price, dividend, financial-statement, and
corporate-action data. J-Quants Free is too delayed and too short for those
requirements. The owner has directed that the project operate without paid
data-provider subscriptions.

Official EDINET supports programmatic filing access with an API key, but it is
not a price service. JPX historical-price files are available for manual
investor lookup, while the published notice asks users not to automate
acquisition and prohibits reproduction. No verified free source currently
satisfies complete, current, automated, ten-year, publicly redistributable
coverage for every required field.

## Decision

Adopt a zero-recurring-data-fee, private local-first operating model:

1. use official EDINET API acquisition for regulatory filings;
2. use owner-controlled CSV bundles for security master, prices, dividends,
   financial supplements, and corporate actions;
3. retain raw and derived real data outside Git and public Pages;
4. publish only fixtures, methodology, and separately approved fields;
5. expose freshness and coverage gaps rather than inventing values;
6. keep provider acquisition separate from normalization and evaluation;
7. treat J-Quants Free as optional delayed corroboration, never the sole
   production foundation.

The canonical operating specification is
`docs/architecture/FREE_DATA_OPERATING_MODEL.md`.

## Rationale

This is the only currently verified path that combines zero recurring provider
fees, legal caution, reproducibility, and the required investment boundaries.
It exchanges automation convenience for owner-controlled evidence and avoids
making a paid subscription a prerequisite.

## Alternatives

- J-Quants Premium: rejected for the current target because it has a recurring fee.
- J-Quants Free only: rejected because the history and delay are inadequate.
- Automate JPX historical-file downloads: rejected because the published notice
  requests manual acquisition and prohibits reproduction.
- Scrape finance portals: rejected because stability, terms, provenance, and
  redistribution are not approved.
- Build a public runtime backend: rejected by current architecture and would
  not solve source rights or zero-cost guarantees.

## Consequences

- Real-data operation is private and local.
- Daily updates may require an owner CSV export.
- Broker-specific mapping profiles will be required.
- GitHub Pages can remain free but cannot automatically become a public
  real-data ranking service.
- EDINET normalization is a substantial, separately tested workstream.
- A paid provider can remain an optional future adapter without changing domain
  rules.

## Risks

- Manual work can be skipped or performed incorrectly.
- Broker CSV formats may change.
- Filed data can lag management forecasts.
- Missing corporate-action data can corrupt historical comparisons.
- GitHub free-tier policy or quotas may change.

## Reconsideration conditions

Reconsider when a legally usable free source supplies complete automated
coverage, the owner approves a paid source, or operational evidence shows that
manual work creates unacceptable correctness risk.

## Related requirements

DATA-REQ-001, DATA-REQ-002, DATA-REQ-003, SEC-REQ-001, OPS-REQ-002.

