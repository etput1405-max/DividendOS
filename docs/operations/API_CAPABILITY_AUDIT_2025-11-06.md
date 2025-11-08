# API Capability Audit - 2025-11-06

- Status: verified by live calls
- Secret handling: key values and record values were not emitted
- Representative security code: `86970`

## Effective J-Quants capability

| Probe | Result |
|---|---|
| Listed-company master, 2025-11-06 | available, 4,417 records |
| Financial summary for 86970 | available, 13 records |
| Price for 86970, 2024-06-03 | available, 1 record |
| Price range for 86970, 2024-06 | available, 20 records |
| Price for 86970, 2025-08-14 | available, 1 record |
| Broad range through current date | HTTP 400 |
| Cash-dividend endpoint | HTTP 403 |
| Financial-details endpoint | HTTP 403 |

This result matches the published Free capability: listed-company master,
OHLC, financial summary, two years of history, twelve-week delay, and five
calls per minute. The account dashboard remains authoritative for the
commercial plan name.

The 2025-11-05 audit observed different current-price behavior. That evidence
remains historical, but this later audit governs the current configuration
because provider entitlements can change.

## EDINET capability

The document-list endpoint accepted the configured API key and returned 281
records for 2025-11-06. The response exposes document ID, filer identity,
security code, filing timestamps, document/form codes, legal status, and
archive-availability flags.

## Operational policy

- Expected J-Quants availability date: run date minus 84 days.
- Maximum request pace: five calls per minute.
- Price bootstrap: seven-calendar-day resumable chunks.
- Target price history: two years, subject to observed entitlement.
- Premium-only fields: explicit unavailable state.
- EDINET: official filing metadata is available; approved CSV/XBRL financial
  normalization remains required before it can fill score inputs.

## Production consequence

The configured APIs are authenticated and useful, but they do not yet satisfy
all formal ranking inputs. No current-price claim, dedicated dividend-event
claim, or financial-details claim may be made from this entitlement.

