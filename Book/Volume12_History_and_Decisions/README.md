# Volume 12 — History and Decisions

## Chapter 1 — Durable records

### Section

History preserves why the system exists, how it changed, what alternatives were
rejected, and under which conditions decisions may change.

## Chapter 2 — Record types

### Section

ADRs capture significant architecture decisions. The Decision Log provides a
concise chronology. Superseded records remain accessible.

## Reference

- [ADR index](ADR/README.md)
- [Decision Log](DECISION_LOG.md)
- [Knowledge Migration Audit](KNOWLEDGE_MIGRATION_AUDIT.md)
- [Release Notes](RELEASE_NOTES.md)
- [Lessons Learned](LESSONS_LEARNED.md)
- [Historical Timeline](HISTORICAL_TIMELINE.md)

## Appendix

ADR status values: Proposed, Accepted, Superseded, Deprecated, Rejected.

## Examples

ADR-0001 records the governance hierarchy instead of silently rewriting it.

## FAQ

**Can an accepted ADR be edited?**  
Only clerical corrections and status/supersession links; changed decisions need
a new ADR.

## Decision

History is append-only and auditable.

## Open Questions

Release-note format, migration-log format, and long-term archival/export policy are TBD.
