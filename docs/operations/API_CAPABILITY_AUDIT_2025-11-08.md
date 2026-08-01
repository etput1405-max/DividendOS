# API Capability Audit — 2025-11-08

- Environment: project owner's Windows account
- Secret handling: values were never printed, logged, persisted in reports, or
  placed in URLs
- Method: small authenticated official API calls with J-Quants pacing at 12.1
  seconds or longer

## J-Quants API v2

| Probe | Result |
|---|---|
| Listed-company master | Accessible; 4,416 records returned |
| One known daily price | Accessible |
| June 2024 monthly range | Accessible; 20 observations |
| Expected delay-boundary price, 2025-08-14 | Accessible; 1 observation |
| Financial summary for representative code | Accessible; 13 records |
| Cash-dividend endpoint `fins/dividend` | Denied by entitlement |
| Financial-detail endpoint `fins/details` | Denied by entitlement |

The account dashboard remains authoritative for the named commercial plan.
Actual endpoint behavior matches the configured Free-compatible operating
policy: a two-year window, newest twelve weeks unavailable, and at most five
calls per minute. DividendOS exposes the actual price basis date and does not
describe delayed data as current.

Daily-price responses contained official v2 raw fields `O/H/L/C/Vo`.
DividendOS uses these unadjusted fields for contemporaneous EPS/BPS/dividend
comparisons. Retroactively adjusted-only records are ineligible for Evaluation
v2.

The API response environment may contain records after DividendOS's configured
`as_of`; normalization retains provenance and evaluation filters every
financial disclosure to `disclosed_at <= as_of`.

## EDINET API v2

| Probe | Result |
|---|---|
| Document list | Authentication accepted; endpoint accessible |

The audited calendar date returned zero documents, which is a valid empty
result and not an authentication failure. Existing normalized annual data is
preserved. Full arbitrary XBRL concept normalization is not claimed.

## Operational conclusion

The current credentials support private local acquisition of master, delayed
unadjusted prices, financial summaries, and EDINET document metadata. They do
not supply dedicated dividend-detail, detailed-financial, complete corporate
action, or public redistribution authority. Those gaps remain explicit rather
than being filled with estimates.
