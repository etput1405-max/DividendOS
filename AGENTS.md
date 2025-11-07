# DividendOS agent instructions

## Authority

Read the governing documents before planning or changing implementation.
Authority descends in this order:

1. `AGENTS.md` — governance and implementation conduct
2. `Book/Volume01_Foundation/INVESTMENT_CONSTITUTION.md` — investment
   purpose, success conditions, and immutable investment principles
3. `docs/DIVIDENDOS_DESIGN_BIBLE.md` — product philosophy and domain boundaries
4. `docs/DIVIDENDOS_SOFTWARE_ARCHITECTURE_AND_SPECIFICATION.md`
5. Accepted ADRs under `Book/Volume12_History_and_Decisions/ADR/`
6. `Book/Volume12_History_and_Decisions/DECISION_LOG.md`
7. Other Book volumes and detailed specifications
8. Roadmap, research, examples, tutorials, and FAQ
9. Code, configuration, data, and tests

If documents at different levels conflict, the higher level wins. If documents
at the same level conflict, or the higher-level intent is insufficient to make
a safe decision, record an Open Question and continue all unaffected work.
Stop the whole task only for an unresolvable conflict between governing
documents, risk of destructive data loss, a required change to investment
philosophy, or a critical security issue.

Documentation is written before implementation. A specification change must
update the Book, relevant specification, ADR or Decision Log where applicable,
and roadmap before code is changed.

Single Sources of Truth and document locations are defined in
`Book/SINGLE_SOURCE_OF_TRUTH.md`. Do not copy normative content into multiple
documents; link to its canonical source.

## Non-negotiable product rules

- Never mix Company Quality with Buying Opportunity.
- Company Quality has a maximum of 600 points.
- Buying Opportunity has a maximum of 400 points.
- Risk Engine is independent from all scores and must not change score values.
- Hard Exclusion takes priority over every score and ranking.
- AI explains recorded evidence only and must never determine a score.
- Separate data acquisition, normalization, evaluation, and presentation.

## Engineering and Git rules

- Do not push directly to `main`; use a dedicated branch and pull request.
- Every behavior change must include proportionate tests.
- Prefer small modules, explicit configuration, pure functions, and
  deterministic outputs.
- Preserve existing behavior unless an approved specification requires change.
- Do not invent missing thresholds, weights, providers, or financial rules.
  Record them as `TBD` or an unresolved decision.
