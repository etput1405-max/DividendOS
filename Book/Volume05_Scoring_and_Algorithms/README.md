# Volume 05 — Scoring and Algorithms

Evaluation Formula v1 is approved and reproducible through
`docs/SCORING_V1.md`, the three rule configuration files, and ADR-0012.

Company Quality is 600 points and never reads market price. Buying Opportunity
is 400 points and compares the company only with its own point-in-time history.
Risk cannot change scores. Hard Exclusion precedes ranking. Required missing
data creates `not_calculable`; no imputation or proportional uplift is allowed.

Future formula changes require a new rule version, ADR, decision record,
regression tests, and an explicit migration/evaluation plan. Historical
synthetic fixtures are test data only and have no investment meaning.
