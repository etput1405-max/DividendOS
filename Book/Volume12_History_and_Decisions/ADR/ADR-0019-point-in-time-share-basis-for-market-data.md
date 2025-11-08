# ADR-0019: Point-in-time share basis for market data

- Status: Accepted
- Date: 2025-11-08
- Deciders: Chief Investment Architect, Chief Data Architect

## Context

The J-Quants adjusted price fields are retroactively recalculated for stock
splits. Financial-summary EPS, BPS, and dividend-per-share values remain on the
share basis of their disclosure. Combining a later retroactively adjusted price
with an earlier unadjusted per-share disclosure produced impossible dividend
yields and valuation ratios. It also introduced a future corporate action into
an earlier as-of evaluation.

Official specification:

- <https://jpx.gitbook.io/j-quants-pro-ja/api-reference/daily_quotes>
- <https://pro.jpx-jquants.com/datasets/9>

The specification identifies `Open/High/Low/Close` as pre-adjustment prices,
identifies the adjusted fields separately, and states that adjusted prices are
retroactively adjusted for corporate actions.

## Decision

J-Quants company-master responses dated after the evaluation `as_of` date are
rejected. When a weekend or holiday query resolves to a future business date,
the Provider performs a bounded, paced backward search and accepts only the
latest response containing no future-dated master row. The provider date is
never clamped or rewritten.

DividendOS uses the unadjusted daily OHLC and volume fields for point-in-time
valuation against contemporaneous per-share financial facts. J-Quants v2 short
field names `O/H/L/C/Vo` and documented long names are both accepted. Adjusted
fields may be retained only as an explicit fallback warning and are not eligible
for Evaluation v2.

J-Quants price records must carry the source-record prefix
`price-unadjusted:`. Legacy `price:` and `price-adjusted-fallback:` records are
excluded from Evaluation v2 until refreshed. Price dates later than the
configured Free-plan availability boundary (`as_of - 84 days`) are also
excluded. This prevents an old, accidentally acquired recent point from being
shown as Free-plan current data.

No dividend, EPS, BPS, or price is multiplied by an inferred split factor.
Corporate actions are never guessed from price jumps or future share counts.

## Consequences

The ranked small universe received a bounded seven-company refresh on
2025-11-08; all 1,701 returned observations contained unadjusted OHLC fields.
The browser read model is pinned to the exact latest price date selected by the
evaluation, so a newer rejected legacy price cannot reappear as the displayed
current price. The refresh did not restart all-market backfill.

Raw price series can have a discontinuity at a
split; a future version may implement point-in-time cumulative adjustment from
confirmed corporate actions, but that is not a v1 release blocker because the
affected metric remains unavailable rather than fabricated.

## Rejected Alternatives

- Divide disclosed dividends by a future share-count ratio: rejected as
  look-ahead bias.
- Continue using current adjusted prices with historical per-share facts:
  rejected as a unit mismatch.
- Infer split ratios from price jumps: rejected as non-auditable.

## Reconsideration Conditions

Adopt a point-in-time corporate-action adjustment engine only after official
effective-date data and regression tests are available.
