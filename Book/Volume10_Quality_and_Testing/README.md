# Volume 10 — Quality and Testing

## Chapter 1 — Quality model

### Section

Quality priorities are correctness, auditability, reproducibility,
maintainability, security/privacy, recoverability, accessibility, and performance.

## Chapter 2 — Test portfolio

### Section

Use Unit, Integration, Regression, Snapshot, and Performance testing according
to risk. Tests must not imply that unresolved formulas are approved.

## Reference

- Architecture specification testing section
- `tests/`
- CI workflows
- [Security and Privacy baseline](SECURITY_AND_PRIVACY.md)

## Appendix

Every fixture declares whether it is illustrative, synthetic, anonymized, or
production-derived.

## Examples

A regression fixture must pin input, configuration version, and expected output.

## FAQ

**Is line coverage the completion criterion?**  
No. Investment invariants, boundary failures, and reproducibility matter more.

## Decision

Documentation freshness and decision traceability are release quality gates.

## Open Questions

See OQ-0010; coverage policy, mutation testing, browser matrix, and security
scanning thresholds are TBD.
