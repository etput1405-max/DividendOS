# Data Provider and Canonical Schema

- Status: Approved baseline
- Version: 1.1
- Date: 2025-11-05
- Owner: Chief Data Architect
- Related ADR: ADR-0009
- Related requirements: DATA-REQ-001, DATA-REQ-002, DATA-REQ-003,
  DATA-REQ-004, OPS-REQ-002

## Purpose

This specification replaces source-specific update orchestration with
replaceable Data Providers while preserving the zero-recurring-data-fee,
private local operating model in ADR-0008.

Provider output is acquisition data. Analysis and ranking code must receive
only canonical domain schemas and must never import a provider adapter.

## Dependency flow

```text
JQuantsProvider | EDINETProvider | CSVProvider | FutureMarketDataProvider
        -> ProviderSnapshot
        -> provider-specific Normalizer
        -> CanonicalDataset
        -> Data Quality and Coverage
        -> approved Analysis Engines
        -> private Ranking artifact
```

GitHub Pages remains a separate allowlisted publication boundary. Real
Provider snapshots, canonical records, reports, and rankings are private by
default.

## DataProvider contract

Every Provider has:

- a stable `provider_id`;
- explicit dataset capabilities;
- a `fetch(ProviderRequest) -> ProviderSnapshot` operation;
- source-specific raw record batches;
- warnings that do not masquerade as records;
- no imports from normalization, analysis, ranking, UI, or AI modules.

Supported adapters:

- `JQuantsProvider`: optional private acquisition of the listed-company master,
  adjusted daily prices, and financial summaries available to the owner's
  configured J-Quants plan;
- `EDINETProvider`: filing metadata and document acquisition;
- `CSVProvider`: canonical-bundle-compatible private CSV acquisition;
- `FutureMarketDataProvider`: a non-operational extension point that returns an
  unsupported warning until an approved source is configured.

Existing class names `EdinetProvider` and `CsvBundleProvider` remain aliases for
backward compatibility.

## J-Quants private-provider boundary

J-Quants API v2 authentication uses `JQUANTS_API_KEY` from the process
environment. The key must never be written to source, URLs, reports, snapshots,
canonical records, browser storage, or exception messages.

The adapter uses only the official API operations and response fields recorded
in the provider contract. The current verified operations are:

- `/v2/equities/master` for the listed-company master;
- `/v2/equities/bars/daily` for adjusted daily OHLC and volume;
- `/v2/fins/summary` for financial summary records.

`/v2/fins/dividend` is plan-dependent and is not available to the currently
configured account. The provider therefore emits an explicit unsupported
notice and does not infer `DividendHistory` from ambiguous summary fields.
Financial-summary fields with unresolved accounting meaning also remain
unmapped rather than being guessed.

J-Quants records and all derived canonical data are private local data. They
must not enter the GitHub Pages build, checked-in fixtures, release ZIP sample
data, or public Actions artifacts. Provider plan names and historical
availability must not be inferred from a single endpoint response; capability
is reported by dataset and request result.

## Canonical schemas

The canonical boundary consists of immutable typed records:

- `Company`
- `PriceHistory`
- `DividendHistory`
- `FinancialStatement`
- `CorporateAction`

Supporting value objects such as price points, dividend events, financial
facts, source references, data states, and warnings remain part of the
canonical package. Provider field names must not appear in analysis function
signatures.

Money and ratios use decimal values rather than binary floats. Dates use ISO
calendar semantics. Missing values remain absent or explicitly stateful and
must not become zero.

## Normalization responsibilities

A provider-specific Normalizer:

- maps raw field names into canonical fields;
- validates dates and decimal values;
- preserves provider and source-record provenance;
- emits a warning for unusable rows;
- does not score, rank, exclude, warn about investment risk, or explain.

EDINET filing-list acquisition does not by itself create a
`FinancialStatement`. XBRL concept mapping remains a separate approved
normalization task.

## CSV compatibility and broker profiles

The current five-file canonical CSV bundle remains supported without changes.

Broker mapping profiles are versioned configuration. A profile defines:

- broker/source ID;
- export kind;
- encoding candidates;
- filename patterns;
- source-header aliases for each canonical field;
- support status and evidence reference.

The system maps only an explicitly selected active profile whose required
headers match. It does not silently guess a broker from a filename.
SBI Securities, Rakuten Securities, and Monex Securities profiles are
registered as `requires_sample` until a redacted current header sample and
export-kind evidence are supplied. The system must not treat trade execution
prices as daily OHLC or holdings snapshots as price history.

## Update pipeline

`python update_data.py` orchestrates:

1. optional J-Quants update attempt when `JQUANTS_API_KEY` is configured;
2. EDINET update attempt;
3. local canonical CSV and explicitly selected broker-import discovery;
4. Provider fetch;
5. provider-specific normalization;
6. canonical merge;
7. semantic differential update;
8. data-quality and coverage checks;
9. evaluation readiness planning;
10. private ranking regeneration attempt;
11. private update report.

Missing optional data creates warnings and a partial execution plan. Examples:

- no prices, with financial statements: Company Quality inputs may proceed;
  Buying Opportunity is skipped;
- no financial statements, with prices: Buying Opportunity inputs may proceed;
  Company Quality is skipped;
- no approved score rule version: ranking regeneration is skipped regardless of
  data coverage.

Provider authentication and network failures create warnings when another
source can still be processed. Filesystem corruption, invalid configuration,
or an unsafe public-output target remain fatal.

## Differential update

The canonical private artifact uses a semantic checksum over canonical facts.
Retrieval timestamps and warning order do not create a false data change.
An unchanged semantic checksum preserves the last-known-good canonical file.

No invalid or empty update may overwrite a non-empty last-known-good artifact.

## Analysis boundary

Analysis modules may import canonical schema types and approved configuration.
They may not import:

- `dividendos.data.providers`;
- provider SDKs;
- broker mapping configuration;
- network or raw acquisition types.

Company Quality, Buying Opportunity, Risk, and Hard Exclusion remain separate
consumers even when they share a canonical dataset.

## Ranking boundary

Ranking generation is invoked after canonical validation. It must:

- run Hard Exclusion before eligibility;
- keep Company Quality and Buying Opportunity separate;
- keep Risk independent;
- refuse to create a formal ranking for an unknown or explicitly
  `unapproved` rule version;
- write only to a private path unless publication approval exists.

This specification does not approve a score formula.

## Acceptance criteria

1. All three requested Provider classes implement one acquisition contract.
2. Existing canonical CSV bundle behavior remains compatible.
3. Canonical records are immutable and provider-neutral.
4. Provider failures and missing datasets produce deterministic warnings.
5. Analysis readiness is derived only from `CanonicalDataset`.
6. Repeated identical canonical facts produce an unchanged result.
7. Ranking executes only for `dividendos-evaluation-v1.0.0`; unmet company data
   or Hard Exclusion evidence produces explicit ineligibility reasons.
8. Public build inputs contain no Provider, raw, canonical-private, or ranking
   real-data artifact.
9. Tests cover adapters, canonical normalization, mapping status, partial
   execution, differential update, and public exclusion.

## Open questions

Broker-specific current headers and export kinds are OQ-0020. EDINET XBRL
concept mapping remains OQ-0019 and accounting normalization questions.
