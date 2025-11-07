# Private Local Application Profile

Status: Implemented with coverage limits  
Decision: ADR-0010 as amended by ADR-0012 and DL-0023

## Public methodology profile

- Reads `data/application-status.json`.
- Contains no synthetic or licensed company record.
- Shows that private real data is unavailable.
- Is safe for the explicit Pages build allowlist.

## Private local profile

- Reads `data/private/read-model/app.json`.
- Displays real company identity, price, dividend when available, score status,
  Risk warnings, Hard Exclusion state, sources, and freshness.
- Stores holdings and watchlist only inside the encrypted browser vault.
- Uses Provider-derived annual dividend for KPI when available.
- Leaves unavailable dividends out of the total instead of treating them as zero.

## Security boundary

- Loopback-only local server.
- No third-party runtime JavaScript.
- Restrictive Content Security Policy.
- PBKDF2-SHA-256 and AES-256-GCM vault.
- Passphrase and derived key remain session-only.
- Public build excludes all private paths.

Current data coverage prevents an eligible formal ranking. Device or browser
compromise while the vault is unlocked remains outside the protection boundary.
