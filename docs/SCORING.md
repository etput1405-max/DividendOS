# DividendOS Scoring

Normative rule version: `dividendos-evaluation-v1.0.0`

The complete reproducible definition is
[`SCORING_V1.md`](SCORING_V1.md). Machine-readable weights and thresholds are
stored in `config/scoring.json`, `config/risk_rules.json`, and
`config/exclusions.json`.

- Company Quality is price-independent and capped at 600.
- Buying Opportunity is independent of Company Quality and capped at 400.
- Buying Opportunity compares each company with its own point-in-time history.
- Risk emits warnings and never mutates a score.
- Hard Exclusion is evaluated before ranking eligibility.
- Missing required data makes the result not calculable; no zero fill or score
  proration is allowed.
- AI cannot set a score, warning, exclusion, or eligibility state.

Legacy fixture component names may remain in test-only compatibility fields.
They are not part of Evaluation Formula v1.
