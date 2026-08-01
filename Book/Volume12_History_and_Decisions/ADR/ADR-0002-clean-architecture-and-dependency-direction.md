# ADR-0002 — Clean Architecture and dependency direction

- Status: Accepted
- Date: 2025-11-03
- Deciders: DividendOS project owner and Chief Architect

## Context

DividendOS must survive changes in data providers, hosting, UI, and automation
without corrupting investment rules. Provider-specific data and browser logic
must not become the domain model.

## Decision

Adopt Clean Architecture as the directional baseline. Dependencies point inward:

`external adapters -> application coordination -> domain policy`

Acquisition, raw storage, normalization, evaluation, publication, presentation,
and optional AI explanation are distinct responsibilities. Domain calculations
prefer pure functions, immutable inputs, explicit configuration, and dependency
injection at boundaries.

## Rationale

- Protects investment policy from infrastructure churn.
- Makes calculations independently testable and reproducible.
- Supports provider neutrality and JSON/CSV replay.
- Allows static deployment without preventing future adapters.

## Alternatives considered

### Single-script pipeline

Rejected as a long-term design because acquisition, transformation, scoring,
and publication would become tightly coupled.

### Framework-first layered architecture

Rejected because a framework would control dependency boundaries and increase
replacement cost before requirements justify it.

### Microservices

Rejected under KISS/YAGNI; current scale and static deployment do not justify
distributed operational complexity.

## Consequences and impact

- More explicit contracts are required.
- Provider payloads require normalization before evaluation.
- Domain code cannot import network, browser, vendor, or AI dependencies.
- A runtime backend remains optional rather than assumed.

## Risks

- Too many ceremonial layers can violate KISS/YAGNI.
- Weak contracts can preserve file separation without real responsibility separation.
- Static delivery may eventually limit private or interactive capabilities.

## Reconsideration Conditions

Reconsider the packaging or deployment topology when measured scale, privacy,
availability, or collaboration requirements exceed the static baseline.
Dependency direction and investment invariants remain unless a higher-authority
specification changes.

## Related Requirements

DATA-REQ-001, DATA-REQ-002, REPRO-REQ-001, AUDIT-REQ-001.

## Related Documents

Architecture Specification, Volume 04 Architecture, Volume 06 Data.
