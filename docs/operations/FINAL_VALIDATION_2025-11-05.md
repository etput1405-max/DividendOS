# DividendOS Private Real-Data v1 Validation

Validation date: 2025-11-05 JST  
Rule version: `dividendos-evaluation-v1.0.0`  
Overall status: **CONSTRAINT-LIMITED — not a complete production ranking**

## Verified

| Area | Result |
|---|---|
| Python compilation | PASS |
| Python tests | PASS — 67 tests, 0 failures |
| JavaScript tests | PASS — 15 tests, 0 failures |
| Windows PowerShell 5.1 launcher | PASS — 42 assertions |
| Public data validation | PASS |
| Private read-model validation | PASS — 4,418 companies |
| Pages allowlist build | PASS — 14 files |
| Real-data browser load | PASS — 4,418 companies, `private-real`, as-of 2025-11-05 |
| Browser console during observed load | PASS — no warnings or errors |
| Formal evaluation execution | PASS — 4,418 evaluated |
| Eligible formal ranking | 0 companies; blocked by evidence/history requirements |
| Allowlisted web Provider tests | PASS |
| Missing/failure behavior | PASS — no synthetic fallback |
| Repeat update conflict regression | PASS |
| Warning metadata refresh | PASS |
| Automatic update dry run | PASS |
| Automatic update runner with network skipped | PASS |
| Encryption/vault tests | PASS |
| Release ZIP inspection | PASS — 183 files, no private/generated path |
| Extracted ZIP launcher retest | PASS — 42 assertions; port released |

## Live API capability evidence

The authenticated audit on 2025-11-05 observed:

- J-Quants master, selected current daily prices, current financial summaries,
  and trading calendar returned successfully.
- Older tested price dates, premium dividend data, short-ratio data, and bulk
  endpoints were not available to the configured entitlement.
- EDINET document-list metadata returned successfully.
- The effective entitlement could not be mapped reliably to a published named
  plan and is therefore recorded by actual endpoint behavior, not assumption.

See `docs/operations/API_CAPABILITY_AUDIT_2025-11-05.md`.

## Stored private data after the verified acquisition

| Dataset | Count |
|---|---:|
| Companies | 4,418 |
| Price histories | 4,418 |
| Price observations | 4,418 |
| Financial statements | 108 |
| Dividend event histories | 0 |
| Corporate actions | 0 |

The private browser projection was generated from those records. It contains no
synthetic company. The public artifact contains no company records.

## Formal ranking result

The engine ran Evaluation Formula v1, Risk, and Hard Exclusion for all 4,418
companies. No company met every data and evidence condition. Main blockers:

- insufficient historical price and annual financial observations;
- unresolved qualitative Hard Exclusion evidence;
- absent dividend event and corporate-action histories;
- unsupported finance-sector model where applicable.

The UI reports zero eligible companies. This is a truthful completed execution,
not a completed investment universe.

## Browser evidence and limitation

Before the last performance patch, the browser showed:

- title `DividendOS`;
- 2025-11-05 as-of date;
- `private-real` source;
- 4,418 loaded companies;
- one explicit empty formal-ranking row;
- no application console error or warning.

The first enterprise-search attempt exposed a performance defect because all
4,418 cards were rendered simultaneously. The code now renders at most 100
matching companies, and all JavaScript tests pass. A fresh visual browser smoke
after that exact patch could not be performed because the browser session
became unavailable. Therefore the post-fix interaction and smartphone layout
are **UNCONFIRMED**, not assumed.

## Security and licensing

- API key values were not printed or written to project artifacts.
- The public build excludes private data and licensed real-company data.
- Yahoo! Finance scraping is prohibited by project policy and not implemented.
- Web acquisition accepts only terms-reviewed HTTPS CSV/JSON entries.
- The encrypted vault remains PBKDF2-SHA-256 plus AES-256-GCM.
- Tests verify that holding plaintext is absent from ciphertext and that a
  wrong passphrase yields no partial data.

## Current-process key observation

At the end of this validation, the Codex sandbox process could not see either
user-scoped API environment variable. The saved private data from the earlier
successful authenticated run was preserved. The later update therefore ran
with provider-missing warnings and did not overwrite facts.

The owner must run `configure_api_keys.ps1 -Mode Status` in the normal Windows
account and repeat configuration if it reports `Missing`.

## Not verified

- fresh authenticated acquisition after the final code changes;
- long-history backfill under the actual API rate limit;
- automatic task registration in the owner's non-sandbox Windows account;
- post-performance-patch browser interaction and mobile visual smoke;
- hosted GitHub Actions;
- GitHub Pages production deployment;
- Firefox, Safari, and Microsoft Edge;
- EDINET XBRL fact normalization;
- qualitative Hard Exclusion evidence monitoring;
- complete formal ranking with at least one eligible company;
- point-in-time backtest.

## Verdict

The real-data Provider, canonical model, Evaluation Formula v1, private read
model, local encrypted workspace, data-empty public profile, and update
automation are implemented and testable. DividendOS must not be described as a
fully completed production investment application because data coverage,
qualitative evidence, authenticated final refresh, and final browser retest
remain incomplete.

## Release candidate

- `DividendOS-Windows-Portable-v0.4.0-rc.1-2025-11-06.zip`
- companion SHA-256 file generated
- 71 runtime files; Book, development tests, private data, `.git`, `dist`,
  caches, bytecode, and nested ZIP files excluded
- every archive path is at most 120 characters
- Windows standard extraction, space-containing path startup, HTML, JavaScript,
  JSON, 404, clean stop, and temporary cleanup passed
