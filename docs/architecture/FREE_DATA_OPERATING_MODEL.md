# Free Data Operating Model

- Status: Approved baseline
- Version: 1.0
- Date: 2025-11-04
- Owner: Chief Data Architect
- Related ADR: ADR-0008
- Related requirements: DATA-REQ-001, DATA-REQ-002, DATA-REQ-003,
  SEC-REQ-001, OPS-REQ-002

## Purpose

This specification defines a DividendOS operating mode with zero recurring
data-provider fees. It does not claim that complete, current, automatically
redistributable Japanese equity data is available without cost.

The free mode is private and local first. GitHub Pages remains a public,
license-reviewed presentation boundary and must not receive private imported
records by default.

## Cost boundary

The following are permitted:

- Python standard-library processing on the owner's machine;
- GitHub Pages and GitHub Actions within the owner's applicable free quotas;
- the official EDINET API using an owner-issued API key;
- CSV files lawfully exported or created by the owner;
- manual downloads where the source explicitly permits the intended use.

The following are not part of free mode:

- paid J-Quants plans;
- unapproved scraping;
- bypassing rate limits or access controls;
- copying third-party datasets into the public repository;
- treating public accessibility as redistribution permission.

Hardware, network access, taxes, broker account costs, and GitHub usage beyond
the applicable free quota are outside the zero-recurring-data-fee definition.

## Source responsibilities

| Data class | Primary free-mode source | Acquisition | Publication default |
|---|---|---|---|
| Regulatory filings and filed financial facts | Official EDINET API | Automated private acquisition with `EDINET_API_KEY` | Private |
| Listed-security master | Owner CSV from a permitted source | Manual import | Private until field-level permission is approved |
| Daily prices and volume | Owner/broker CSV | Manual import | Private |
| Dividend forecasts and events | Owner CSV backed by filings or issuer disclosure | Manual import; later EDINET extraction where supported | Private |
| Corporate actions | Owner CSV backed by exchange, broker, or issuer evidence | Manual import | Private |
| Synthetic development records | Checked-in fixtures | Automated | Public when clearly labeled synthetic |

JPX historical-price pages are not an automated source for free mode. Their
published notice requests manual acquisition and prohibits reproduction of the
files. Any owner download remains a private evidence input and is never
committed or republished.

J-Quants Free may be used only as an optional, explicitly delayed comparison
source. It must not be the sole basis for freshness-sensitive output or the
ten-year valuation history.

## Free import bundle

The owner-managed directory is:

`data/private/free-import/`

It is excluded from Git. The bundle contains:

- `listed_companies.csv`
- `daily_prices.csv`
- `financials.csv`
- `dividends.csv`
- `corporate_actions.csv`

Required acquisition headers are versioned in
`config/free_data_sources.json`. Acquisition preserves values as text. Type
conversion, identifier reconciliation, accounting interpretation, adjustment,
validation, and scoring occur in later stages.

An empty template is not a successful data update. A bundle is ready only when
all required files have valid headers and contain records required by the
requested operation.

## EDINET boundary

The EDINET adapter may:

- retrieve the daily document list;
- download a selected document archive;
- record request date, document ID, retrieval time, source, and checksum.

It may not:

- infer accounting meaning during acquisition;
- silently map arbitrary XBRL concepts into canonical metrics;
- calculate scores;
- expose the API key in URLs, logs, exceptions, manifests, or artifacts;
- claim price, dividend-event, or corporate-action coverage not supplied by
  the selected filing.

XBRL concept mapping, restatement handling, consolidation scope, period
selection, and point-in-time normalization require separate specifications and
tests.

## Processing boundary

```text
EDINET API / owner CSV
  -> immutable private raw snapshot
  -> provenance and checksum
  -> source-specific normalization
  -> canonical validation
  -> coverage report
  -> derived metrics
  -> Hard Exclusion
  -> Company Quality | Buying Opportunity | Risk
  -> private local read model
  -> optional license-reviewed public projection
```

No acquisition adapter imports or invokes evaluation logic.

## Operating profiles

### Private local profile

This is the supported target for real owner data:

- secrets and imported data stay outside source control;
- generated real-data read models stay in a private output directory;
- the owner serves the private artifact locally;
- public Pages continues to show fixtures or approved non-restricted fields.

### Public Pages profile

This profile contains only:

- application code;
- methodology;
- synthetic fixtures;
- fields whose source and redistribution permission are recorded as approved.

The public profile is not permitted to fall back to private real data.

## Freshness and coverage

Free mode reports source freshness independently for each data class. A new
price CSV does not make financials or dividend forecasts fresh. Missing,
delayed, stale, invalid, and unsupported states remain explicit.

Ranking and recommendations remain blocked when their approved required inputs
are incomplete. The system must degrade to a coverage report, not manufacture
values or reuse stale data without disclosure.

## Acceptance criteria

The foundation is complete when:

1. the CSV bundle validator rejects missing files, missing headers, and empty
   required datasets;
2. the EDINET adapter authenticates only from an environment secret and redacts
   that secret on failures;
3. identical CSV bytes and configuration produce identical acquisition records;
4. imported files and private outputs are ignored by Git;
5. the public artifact allowlist excludes all private paths;
6. provenance records distinguish EDINET, owner CSV, and synthetic fixtures;
7. tests verify the above without requiring live credentials;
8. a live EDINET check and one real owner CSV import are recorded before the
   mode is called operational.

## Known limitations

- Manual CSV export is operational work.
- CSV layouts differ by broker and require explicit mapping profiles.
- EDINET is filing data, not a market-price service.
- Ten-year price and dividend histories require lawful owner-supplied history.
- Point-in-time corporate-action adjustment is not yet implemented.
- Public real-company publication remains blocked pending field-level rights.
- Evaluation Formula v1 is approved independently of data access. Individual
  companies remain not calculable when required coverage is absent.
