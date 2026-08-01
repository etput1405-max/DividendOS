# ADR-0006 — Static GitHub delivery and configuration-driven rules

- Status: Accepted baseline
- Date: 2025-11-03
- Deciders: Project Owner and Chief Software Architect

## Context

The current product needs auditable offline processing and static delivery,
without the operational burden of a runtime backend. Rules require visible
versions, while arbitrary executable configuration would reduce safety.

## Decision

Use GitHub Pages for static presentation and GitHub Actions/Python for
validation, tests, data builds, and reviewed updates. Keep rules
configuration-driven when configuration improves auditability; keep complex
formulas in typed, tested pure code. Configuration cannot execute arbitrary code.

## Rationale

This supports low-cost operation, reviewable changes, reproducibility, and
provider-independent builds while following KISS/YAGNI.

## Alternatives

- Runtime backend now: rejected without requirements for private server state.
- Formula-in-JSON engine: rejected because it can become an unsafe hidden language.
- Hard-coded policy constants: rejected because versions and review are obscured.

## Consequences

Public artifacts must exclude secrets and private holdings. Repository rulesets
must enforce PRs. A future backend requires a new ADR.

## Risks

Private Portfolio needs may exceed Pages. Third-party Actions create
supply-chain exposure. Publishing the repository root can expose unnecessary files.

## Reconsideration Conditions

Measured privacy, security, scale, availability, or interaction requirements
justify a topology review.

## Related Requirements

REPRO-REQ-001, DATA-REQ-002, AUDIT-REQ-001.

## Related Documents

Architecture Specification, Volume 09, Volume 10.
