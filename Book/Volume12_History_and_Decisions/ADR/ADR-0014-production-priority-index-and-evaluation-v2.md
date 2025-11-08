# ADR-0014: Production priority index and Evaluation Formula v2

- Status: Accepted
- Date: 2025-11-06
- Deciders: Project Owner, Chief Investment Architect, Chief Software Architect
- Owner approval: explicit

## Context

The application must lead with actionable ranking rather than development
progress. The owner requested a mobile-first 0–100 view incorporating dividend
quality, valuation, financial health, growth, timing, and risk. A subtractive
Risk score would conflict with the Investment Constitution, which fixes
Company Quality at 600, Buying Opportunity at 400, and Risk as independent.

## Decision

Adopt `docs/SCORING_V2.md` and rule version
`dividendos-evaluation-v2.0.0`.

Keep the constitutional scores independent. Add a presentation-only Investment
Priority Index equal to their complete arithmetic total divided by ten. Add
explicit Dividend Quality, Financial Health, Growth, own-history Valuation, and
Price Timing facets inside their correct constitutional dimension.

Risk does not subtract points. High or critical warnings produce an
`investment_hold` state. Hard Exclusion remains the pre-ranking gate. Sector
peer evidence is contextual or subordinate evidence only; same-company history
remains the primary valuation basis.

## Rationale

- A 0–100 view improves mobile screening without erasing score meaning.
- Risk cannot be compensated for by a high valuation or quality score.
- The selected facets match the owner's investment objective while preserving
  the 600/400 separation.
- A versioned fair-value range is more honest than one asserted target price.
- Strict missingness prevents incomplete data from appearing as a recommendation.

## Alternatives

- Replace 600/400 with one subtractive score: rejected because it amends an
  immutable investment boundary and permits conceptual compensation.
- Display only 600/400: rejected because it does not meet the approved
  mobile-screening requirement.
- Let Risk alter ranking points: rejected because warnings and exclusions have
  different meanings from business quality or price.
- Use cross-sectional peer percentiles as the primary valuation score: rejected
  because industry composition can hide a company's own valuation regime.

## Consequences

The UI must always disclose both source scores beside the index. Existing v1
results remain reproducible and require no destructive migration. V2 may remain
not calculable when provider history, dividend classification, or Hard
Exclusion evidence is incomplete. A production label cannot be issued merely
because the interface renders.

## Risks

- Expert weights may be overfit or economically weak. Mitigation: versioned
  point-in-time backtesting before claims.
- A normalized index may be mistaken for advice. Mitigation: clear label,
  evidence drill-down, Risk hold state, and disclaimer.
- Data coverage can leave no eligible companies. Mitigation: acquisition
  backfill and explicit coverage status, never synthetic fallback.

## Reconsideration Conditions

Reconsider after a bias-controlled backtest, material provider-contract change,
evidence that the weights defeat the dividend-income objective, or an explicit
owner-approved Constitution amendment.

## Related Requirements

SCORE-REQ-001, SCORE-REQ-002, RISK-REQ-001, DATA-REQ-001, UI-REQ-001

## Related Documents

- `Book/Volume01_Foundation/INVESTMENT_CONSTITUTION.md`
- `docs/DIVIDENDOS_DESIGN_BIBLE.md`
- `docs/SCORING_V2.md`
- `Book/OPEN_QUESTIONS.md` OQ-0021
- ADR-0003, ADR-0004, ADR-0012

