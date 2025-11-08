# Application Component — AI Explanation

## Chapter 1 — Allowed role

### Section

AI may explain already-recorded evidence. It cannot set scores, change rules,
decide Risk or Hard Exclusion, fill missing values, or issue a hidden buy/sell
decision.

## Chapter 2 — Isolation

### Section

AI receives an allowlisted explanatory projection and has no mutation path to
canonical or evaluation data. Core functionality must work without AI.

## Reference

- Design Bible AI section
- Future model/provider documentation: TBD

## Appendix

AI output must be labeled as generated explanation and distinguish source facts
from narrative.

## Examples

Allowed: explain which deterministic inputs produced an approved score.  
Forbidden: infer a missing ROIC and assign points.

## FAQ

**May AI recommend a rule change?**  
It may draft a proposal, but only human-governed specification and decision
processes can approve it.

## Decision

AI is optional, explanatory, and read-only with respect to investment decisions.

## Open Questions

See OQ-0009.
