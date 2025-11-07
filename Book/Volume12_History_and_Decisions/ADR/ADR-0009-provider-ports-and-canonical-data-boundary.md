# ADR-0009 - Provider ports and canonical data boundary

- Status: Accepted baseline
- Date: 2025-11-04
- Deciders: Project Owner, Chief Data Architect, Chief Software Architect

## Context

Free mode currently has separate EDINET and CSV adapters, but update
orchestration and analysis-ready schemas are incomplete. Manual CSV processing
must decrease without coupling investment rules to one source.

Broker CSV exports differ by export kind and can represent holdings,
transactions, comparison data, or other concepts. Those records cannot be
interchanged without explicit mappings.

## Decision

Adopt a DataProvider acquisition port, ProviderSnapshot raw contract,
provider-specific Normalizers, and immutable canonical schemas for Company,
PriceHistory, DividendHistory, FinancialStatement, and CorporateAction.

Analysis receives only `CanonicalDataset`. Add EDINETProvider, CSVProvider, and
a deliberately non-operational FutureMarketDataProvider extension point.

Preserve the canonical five-file CSV bundle. Add configuration-driven broker
profile detection, but keep unverified SBI, Rakuten, and Monex mappings disabled
until current redacted header samples are supplied.

## Rationale

This preserves Clean Architecture, makes sources replaceable, reduces repeated
manual transformation after a mapping is approved, and prevents provider
semantics from contaminating investment logic.

## Alternatives

- Let analysis call each Provider: rejected because it couples domain rules to
  network and vendor formats.
- Force all Providers into one vendor-shaped response: rejected because vendor
  semantics would become the domain model.
- Guess broker headers: rejected because export formats and meanings differ.
- Implement ranking formulas now: rejected because production scoring rules are
  unapproved.

## Consequences

- More explicit contracts and mapping code are required.
- Provider acquisition and normalization can evolve independently.
- Missing data becomes a coverage warning and partial execution plan.
- Ranking orchestration exists before production ranking formulas and reports a
  truthful skipped state.
- A broker profile becomes active only after evidence and tests.

## Risks

- Canonical schemas may need versioned migrations.
- Incorrect source-to-canonical mapping can be financially harmful.
- Partial execution can be misunderstood unless warnings remain visible.
- Provider capability drift requires contract tests.

## Reconsideration conditions

Reconsider the schema version when real source evidence cannot be represented
without ambiguity. Do not remove the canonical boundary merely for adapter
convenience.

## Related requirements

DATA-REQ-001, DATA-REQ-002, DATA-REQ-003, DATA-REQ-004, OPS-REQ-002.

