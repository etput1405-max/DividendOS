# Volume 04 — Architecture

## Chapter 1 — System shape

### Section

Clean Architecture governs dependency direction. External providers and UI are
replaceable details; investment rules are protected domain policy.

## Chapter 2 — Engineering principles

### Section

Use SOLID, DRY, KISS, and YAGNI contextually. Prefer dependency injection at
boundaries, pure functions for calculations, immutable inputs, validated
configuration, and explicit rule engines.

## Reference

- `docs/DIVIDENDOS_SOFTWARE_ARCHITECTURE_AND_SPECIFICATION.md`
- ADR-0002

## Appendix

Target dependency direction:
`adapter -> application -> domain`; never `domain -> adapter`.

## Examples

A data-provider adapter may change without changing a Company Quality rule.

## FAQ

**Does Clean Architecture require many frameworks?**  
No. Boundaries and dependency direction matter; YAGNI prohibits ceremonial
layers without current value.

## Decision

Clean Architecture is the architectural baseline. See ADR-0002.

## Open Questions

Formal module/package boundaries for the future production implementation are TBD.
