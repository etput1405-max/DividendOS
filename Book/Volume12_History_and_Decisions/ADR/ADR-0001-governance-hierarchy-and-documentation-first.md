# ADR-0001 — Governance hierarchy and Documentation First

- Status: Accepted
- Date: 2025-11-03
- Deciders: DividendOS project owner and Chief Architect

## Context

The repository described the Design Bible as the highest authority, while a
new governance mandate placed `AGENTS.md` first and required a permanent Book.
Without an explicit hierarchy, contributors could select whichever document
supported a preferred implementation.

## Decision

Authority descends as follows:

1. `AGENTS.md`
2. Investment Constitution
3. DividendOS Design Bible
4. Software Architecture & Specification
5. Accepted ADRs
6. Decision Log
7. Other Book volumes and detailed specifications
8. Roadmap, Research, Examples, Tutorials, FAQ
9. Code, configuration, data, and tests

Design, specification, and decision records precede implementation. Conflicts
at the same authority level or insufficient higher-level guidance stop
implementation and create an Open Question.

## Rationale

- Governance behavior belongs in contributor instructions.
- Mission and philosophy remain protected in the Design Bible.
- Architecture cannot silently override product invariants.
- Decisions become traceable and knowledge survives contributor turnover.

## Alternatives considered

### Design Bible as sole highest authority

Rejected because it mixes product philosophy with contributor governance and
does not define handling for peer-document conflicts.

### Code as executable truth

Rejected because legacy or accidental implementation could override purpose.

### No fixed hierarchy

Rejected because ambiguity creates inconsistent decisions and knowledge loss.

## Consequences and impact

- `AGENTS.md` must remain concise and governance-focused.
- Changes may require multiple documentation updates before code.
- Delivery may slow initially but avoids undocumented architectural drift.
- Book governance, ADRs, Decision Log, and Open Questions become required assets.

## Risks

- Documentation can become ceremony if traceability is not reviewed.
- Stale higher-level documents can block valid change.
- Duplicated normative text can create hidden peer conflicts.

Mitigation: Single Source of Truth register, metadata, link checks, and periodic review.

## Reconsideration Conditions

Reconsider only if the hierarchy creates a demonstrated governance failure.
Changing it requires a new ADR, owner approval, and synchronized updates to
`AGENTS.md`, the Book, and Decision Log.

## Related Requirements

BUS-REQ-001, REPRO-REQ-001, AUDIT-REQ-001.

## Related Documents

`AGENTS.md`, Investment Constitution, Book Governance,
`Book/SINGLE_SOURCE_OF_TRUTH.md`.
