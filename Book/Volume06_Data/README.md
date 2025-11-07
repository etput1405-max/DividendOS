# Volume 06 — Data

## Chapter 1 — Data lifecycle

### Section

Acquisition, raw immutable storage, normalization, domain evaluation,
publication, and presentation are separate stages.

## Chapter 2 — Provenance

### Section

Durable records require source, period, retrieval metadata, schema version,
transformation version, rule version, and quality state.

## Reference

- [Current and target Data Dictionary](DATA_DICTIONARY.md)
- Architecture specification
- [Free Data Operating Model](../../docs/architecture/FREE_DATA_OPERATING_MODEL.md)
- [Provider and Canonical Schema](../../docs/architecture/DATA_PROVIDER_AND_CANONICAL_SCHEMA.md)
- Provider documentation and licensing:
  [Data License Register](../../docs/compliance/DATA_LICENSE_REGISTER.md)

## Appendix

Target states distinguish valid, not applicable, missing, stale, invalid,
provider failure, and unsupported.

## Examples

Synthetic records exist only in test fixtures. The public runtime contains no
company records; the local runtime reads the private real-data projection.

## FAQ

**Can an API response be scored directly?**  
No. It must pass through normalization into a canonical contract.

## Decision

The system remains provider-neutral and reproducible from JSON/CSV.
ADR-0008 selects a zero-recurring-data-fee private baseline. ADR-0011 adds
optional J-Quants and ADR-0013 permits only reviewed structured Web sources.
ADR-0009 requires Provider snapshots to pass through provider-specific
normalization into immutable canonical schemas before analysis.

## Open Questions

See OQ-0019 and OQ-0020; broker evidence, XBRL mapping, retention, and migration
details remain incomplete.
