# ADR-0016: EDINET annual-report CSV normalization

- Status: Accepted
- Date: 2025-11-06
- Deciders: Chief Investment Architect, Chief Data Architect, Chief Software Architect

## Context

The verified J-Quants Free entitlement supplies delayed prices and financial
summaries, but it does not supply the dedicated cash-dividend or detailed
financial-statement endpoints required by the current ranking formula.
EDINET is the official primary source for statutory filings. Live API checks
confirmed that annual securities reports (`docTypeCode=120`) with
`csvFlag=1` can be downloaded as type-5 ZIP archives and contain a
UTF-16, tab-delimited `jpcrp030000-asr` CSV.

The annual report contains five-period summary facts, disclosure timestamps,
consolidated/non-consolidated contexts, audit material, and source document
identity. Treating the filing list alone as financial evidence is invalid.
Searching free text for risk words is also unsafe because standard audit
boilerplate describes modified opinions and going-concern procedures even
when no such opinion or uncertainty exists.

## Decision

DividendOS will normalize only explicitly mapped EDINET taxonomy concepts from
the annual-report CSV:

- provider acquisition downloads filing metadata and the immutable type-5
  archive;
- the EDINET normalizer parses the official header, encoding, context, unit,
  and value columns;
- summary contexts `CurrentYear` and `Prior1Year` through `Prior4Year` are
  mapped to fiscal periods derived from the filing period end;
- `_NonConsolidatedMember` contexts are kept separate from consolidated or
  group summary contexts;
- numeric facts retain their original unit meaning and missing markers remain
  missing;
- the submitted timestamp is the availability timestamp for point-in-time
  evaluation;
- corrections remain distinct disclosures and newer filings win only through
  the existing point-in-time selection rules;
- going-concern evidence is based on the dedicated notes concept, never on a
  generic keyword hit in audit boilerplate;
- the parser may emit explicit unsupported or invalid warnings, but may never
  infer an unavailable value or substitute zero.

Historical acquisition is bounded and resumable. Normal daily operation checks
recent filing dates. Backfill may scan older date windows and prioritize
companies with usable positive forecast dividends, but acquisition priority
must not alter any investment score.

## Rationale

This preserves the official-source, zero-recurring-fee operating model while
keeping acquisition, normalization, evaluation, and presentation separate.
The five-period summary materially reduces the number of archives needed for
dividend and growth history, while strict concept mapping prevents semantic
substitution.

## Alternatives

1. **Scrape financial portals.** Rejected because terms, provenance,
   reproducibility, and adjustment meaning are not sufficiently controlled.
2. **Treat J-Quants summary as complete history.** Rejected because the live
   entitlement and official plan table do not provide the required history or
   dedicated datasets.
3. **Use text keyword matching for all risks.** Rejected because standard
   report wording produces false positives and an AI-only conclusion is not
   auditable.
4. **Map similar accounting labels as equivalents.** Rejected because
   operating income, ordinary income, net assets, and equity are not
   interchangeable.

## Consequences

- Formal ranking remains unavailable for a company until every required
  scoring and Hard Exclusion input is supported by verified evidence.
- EDINET facts can supplement J-Quants facts without exposing provider fields
  to the scoring engine.
- A company may have partial five-year coverage while operating-income or
  other detailed facts remain shorter. The UI must show this as data
  insufficiency rather than a synthetic score.
- Private EDINET archives and derived data are not included in GitHub Pages or
  the public release sample.

## Risks

- Taxonomy changes can invalidate a concept mapping. Mitigation: versioned
  mapping, unknown-concept tolerance, fixtures, and live capability audits.
- Relative-year context derivation can fail for leap-day fiscal years.
  Mitigation: calendar-end clamping with tests.
- Large backfills can overload the API or local storage. Mitigation: bounded
  date windows, document limits, differential merge, and explicit progress.
- Annual-report risk notes do not cover every current event. Mitigation:
  Hard Exclusion remains unknown until the necessary primary evidence source
  is integrated; absence is never inferred from silence.

## Reconsideration Conditions

A licensed structured provider supplies fresher, complete, point-in-time
financial, dividend, corporate-action, and risk evidence with equivalent
provenance and lower operational risk.

## Related Requirements

- DATA-REQ-001
- DATA-REQ-002
- DATA-REQ-003
- OPS-REQ-002
- INV-REQ-001

## Related Documents

- `docs/architecture/EDINET_ANNUAL_CSV_INGESTION.md`
- `docs/architecture/DATA_PROVIDER_AND_CANONICAL_SCHEMA.md`
- `docs/SCORING_V2.md`
- ADR-0007, ADR-0009, ADR-0014, ADR-0015
