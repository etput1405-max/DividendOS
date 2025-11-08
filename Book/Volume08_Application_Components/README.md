# Volume 08 — Application Components

## Chapter 1 — Current baseline

### Section

DividendOS currently has no runtime backend. Python performs offline build,
normalization, validation, and future evaluation in GitHub Actions.

## Chapter 2 — Application boundaries

### Section

Future use cases coordinate domain rules through explicit ports. Filesystem,
network, databases, and queues remain adapters.

## Reference

- Architecture specification
- ADR-0002
- [AI Explanation component](AI.md)

## Appendix

Adding a runtime service, database, or authentication requires an ADR and
security/privacy review.

## Examples

A provider client implements an acquisition port; it cannot be imported by a
score formula.

## FAQ

**Is a backend required now?**  
No. YAGNI preserves the static baseline until requirements justify change.

## Decision

Static/offline processing remains the baseline.

## Open Questions

Runtime hosting, persistence, authentication, observability, recovery targets,
and interface contracts are TBD.
