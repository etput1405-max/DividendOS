# ADR-0003 — Independent investment decision dimensions

- Status: Accepted
- Date: 2025-11-03
- Deciders: DividendOS project owner and Chief Investment Architect

## Context

Dividend investing fails when business quality, price attractiveness, risk
warnings, and disqualifying events are collapsed into one opaque number.
DividendOS requires each question to retain its own meaning.

## Decision

Maintain four independent decision dimensions:

1. Hard Exclusion — evaluated first for eligibility
2. Company Quality — price-independent, maximum 600
3. Buying Opportunity — independent of Company Quality, maximum 400, primarily
   compared with the same company's valuation history
4. Risk Engine — warnings only, no score effect

AI may explain recorded evidence but cannot determine any dimension.

## Rationale

- Prevents an attractive price from disguising a weak business.
- Prevents a strong company from disguising a poor entry point.
- Keeps severe risk and exclusion evidence visible.
- Makes decisions auditable and understandable.

## Alternatives considered

### One composite 1,000-point ranking

Rejected as the primary decision model because compensation between dimensions
can hide economically different situations. An arithmetic sum may be displayed
only with both components visible and cannot override exclusions or warnings.

### Risk penalties inside scores

Rejected because warnings would become invisible deductions and could be offset
by unrelated strengths.

### AI-generated holistic rating

Rejected because it is not sufficiently deterministic, auditable, or governed.

## Consequences and impact

- Separate contracts, rules, tests, and UI presentation are required.
- Rankings must explicitly define which dimension drives ordering.
- Missing data cannot be silently substituted across dimensions.
- Formal score formulas remain blocked by OQ-0002 and OQ-0003.

## Risks

- Users may misread an arithmetic 1,000-point total as the only decision.
- Separate dimensions require more explicit UI and ranking rules.
- Missing-data policy can still create accidental cross-dimension bias.

## Reconsideration Conditions

The separation is a Design Bible invariant. It may change only through an
explicit higher-authority product-policy revision, not an architecture ADR alone.

## Related Requirements

SCORE-REQ-001, SCORE-REQ-002, SCORE-REQ-003, RISK-REQ-001,
RISK-REQ-002, AI-REQ-001.

## Related Documents

Investment Constitution, Design Bible, Scoring Contract, Volume 05.
