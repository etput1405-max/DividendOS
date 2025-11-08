# ADR-0005 — Annual dividend income as primary KPI

- Status: Accepted
- Date: 2025-11-03
- Deciders: Project Owner and Chief Investment Architect

## Context

DividendOS supports long-term income compounding rather than short-term price
optimization. Total return remains important but does not express the primary
life objective.

## Decision

Annual dividend income is the primary KPI. Dividend growth, dividend-cut rate,
and total return follow. Forecast/actual, gross/net, FX, tax, and special
dividend views remain separately labeled; their convention is unresolved.

## Rationale

This aligns product behavior with the goal of dividend income exceeding living
costs and makes reinvestment compounding observable.

## Alternatives

- Total return first: rejected as misaligned with product purpose.
- Current yield first: rejected because it encourages yield chasing.
- Portfolio market value first: rejected because price volatility can dominate income progress.

## Consequences

Portfolio and Dashboard information hierarchy must reflect KPI priority.
Atomic dividend events and transparent calculation conventions are required.

## Risks

Optimizing income alone can encourage concentration, weak coverage, or
unsustainable payout. Risk and quality constraints remain independent safeguards.

## Reconsideration Conditions

Only a change to the Investment Constitution or project owner's long-term life
objective can change the primary KPI.

## Related Requirements

BUS-REQ-001, KPI-REQ-001.

## Related Documents

Investment Constitution, Product Areas, OQ-0006, OQ-0017.
