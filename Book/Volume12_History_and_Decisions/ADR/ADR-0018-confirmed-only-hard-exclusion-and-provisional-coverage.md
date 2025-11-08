# ADR-0018: Confirmed-only Hard Exclusion and coverage-aware provisional scores

- Status: Accepted
- Date: 2025-11-07
- Deciders: Project Owner, Chief Investment Architect, Chief Software Architect
- Supersedes: the formal/research separation in ADR-0017
- Owner approval: explicit

## Context

Treating an unverified Hard Exclusion item as if it were confirmed removed every
real company from the ranking. Requiring every metric before displaying either
constitutional score also prevented otherwise substantial official evidence
from being used while the free-plan backfill was still incomplete. The owner
requires one operational ranking that distinguishes uncertainty instead of
hiding companies.

## Decision

Only a Hard Exclusion with `status=triggered` and traceable evidence removes a
company before ranking. `unknown` never means safe, but it does not exclude the
company. The UI displays the unresolved rules, data confidence, and the label
`要確認`.

The approved metrics, mappings, and 600/400 weights are frozen. When some metric
inputs are missing, a dimension may publish a provisional score only when the
configured coverage floor is met:

`provisional score = available points / available maximum * dimension maximum`

Missing metrics remain `missing`; they are neither assigned zero nor fabricated.
The score is marked `provisional`, the available weight and missing metric IDs
are disclosed, and data confidence is the available metric weight divided by
1,000. The v1 floors are 65% for Company Quality and 70% for Buying Opportunity.
Below either floor the Priority Index remains unavailable.

One ranking contains five mutually exclusive decision states:

1. `investment_candidate`: complete or sufficiently covered evidence, no
   unresolved Hard Exclusion, no hold-level Risk;
2. `conditional_candidate`: no confirmed Hard Exclusion, but a provisional
   dimension or lower data confidence;
3. `evidence_required`: one or more Hard Exclusion checks are unresolved;
4. `investment_hold`: confirmed high/critical Risk, with scores still visible;
5. `hard_excluded`: confirmed Hard Exclusion, absent from the default ranking.

State precedence is Hard Exclusion, confirmed Risk hold, unresolved evidence,
conditional coverage, then investment candidate. Risk never changes points.

## Rationale

This uses real partial evidence without claiming that missing facts are zero or
that unverified risks are absent. Coverage-normalization preserves the approved
relative metric weights among observed facts and makes uncertainty explicit.

## Alternatives

- Exclude every unknown: rejected by the owner because it creates a useless
  zero-company production screen.
- Fill missing metrics with zero: rejected because it confuses absence with poor
  performance.
- Keep separate formal and research rankings: superseded by the owner's required
  single ranking with decision-state labels.
- Add more factors before release: rejected; the v2 factor set is frozen.

## Consequences

Provisional scores are less reliable than complete scores and must never lose
their coverage label. Rankings may change as missing evidence arrives even when
company performance does not change. Point-in-time inputs, source dates, and
the J-Quants delay remain visible.

## Reconsideration Conditions

Reconsider the coverage floors only after point-in-time backtesting or evidence
that they systematically distort the dividend-income objective. Any change
requires a new rule version and ADR.

## Related Documents

- `docs/SCORING_V2.md`
- ADR-0014, ADR-0017

