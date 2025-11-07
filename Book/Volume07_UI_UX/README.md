# Volume 07 — UI/UX

## Chapter 1 — Product surfaces

### Section

Implemented surfaces are Dashboard, Ranking, Company Detail, Portfolio,
Watchlist, Backtest, Coverage, and Settings.

## Chapter 2 — Presentation integrity

### Section

UI formats and explores published read models. It does not invent values,
silence warnings, override exclusions, or merge the two scores opaquely.

## Reference

- Design Bible UI section
- Accessibility standards: TBD

## Appendix

The local UI reads a private real-data projection. The public UI contains no
company data and reports that real data is unavailable.

## Examples

An excluded company may remain visible for explanation but cannot appear as
ranking-eligible.

## FAQ

**Can Ranking hide the independent dimensions behind a 1,000-point total?**  
No. Both scores remain visible; Hard Exclusion precedes eligibility and Risk
does not reduce either score.

## Decision

Presentation is a replaceable outer layer and uses relative paths for project Pages.

## Open Questions

Information architecture, routes, default ranking, accessibility target, and
responsive/performance budgets are TBD.
