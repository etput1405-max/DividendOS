# ADR-0017: Research queue beside the formal ranking

- Status: Accepted
- Date: 2025-11-06
- Deciders: Project Owner, Chief Investment Architect, Chief Software Architect
- Owner approval: explicit approval of the production priority-index direction

## Context

The formal ranking correctly rejects a company when any Hard Exclusion is
triggered or unresolved. During initial evidence backfill this can produce zero
formally eligible companies even when both constitutional scores are
calculable. An empty investment screen hides useful acquisition progress, but
displaying such companies as formally ranked would falsely imply that the
evidence gate has passed.

## Decision

The private application may display a separate **research queue** ordered by the
same deterministic display-only Investment Priority Index.

- A formal rank exists only for `eligible=true`.
- A research position is prefixed with `R` and is never stored or presented as
  a formal rank.
- Research candidates must have both constitutional scores and a Priority
  Index, must not have a triggered Hard Exclusion, and must show
  `evidence_required` or another non-formal investment state.
- An unresolved Hard Exclusion remains visible and continues to prevent formal
  ranking and alerts.
- A triggered Hard Exclusion is not shown in the default research queue.
- Filters may explicitly separate formal candidates, evidence-required
  candidates, and investment holds.
- The UI must always show the formal eligible count beside the displayed
  research count.

The research queue is a triage surface for completing evidence and reviewing
calculations. It is not an investment recommendation.

## Rationale

This gives the owner a useful, data-driven screen during gradual free-plan
backfill without weakening Hard Exclusion, fabricating evidence, or hiding the
fact that no formal recommendation is yet possible.

## Alternatives

- Show only the empty formal ranking: rejected because it prevents inspection
  of otherwise reproducible calculations.
- Treat unknown evidence as not triggered: rejected because absence of
  evidence is not evidence of absence.
- Give research candidates an ordinary numerical rank: rejected because it is
  visually indistinguishable from formal eligibility.

## Consequences

The browser sorting function operates on reviewable scored records, while
formal ranking generation remains unchanged. Tests must verify that triggered
Hard Exclusions stay absent and that research records remain visibly
non-formal. Alerts remain restricted to formally eligible records or verified
Risk holds as defined by their own rules.

## Reconsideration Conditions

Reconsider after verified automated evidence makes the formal eligible universe
stable, or if user testing shows that the `R` prefix and status labels are not
sufficient to prevent misinterpretation.

## Related Documents

- `docs/SCORING_V2.md`
- `Book/Volume01_Foundation/INVESTMENT_CONSTITUTION.md`
- ADR-0014

