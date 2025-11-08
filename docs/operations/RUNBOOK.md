# DividendOS Operations Runbook

Status: Private local real-data v1  
Updated: 2025-11-08

## Operating boundary

DividendOS has two delivery profiles:

1. Private local profile: J-Quants, EDINET, normalized facts, rankings,
   encrypted holdings, logs, credentials, and backups remain on the owner's PC.
2. Public Pages profile: application shell and data-empty methodology status
   only. It contains no Provider company record, holding, key, log, or backup.

Do not bind the private profile to a non-loopback interface or copy
`data/private` into `dist`.

## First-time Windows setup

1. Extract the ZIP completely.
2. Run `Configure-API-Keys.cmd`.
3. Confirm both entries report `Configured`.
4. Run `Update-Data-Now.cmd`.
5. Review `data/private/reports/latest-update.json` and the app's Data Quality
   screen.
6. Run `Install-Automatic-Update.cmd` once.
7. Run `Start-DividendOS.cmd`.

## Start and stop

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\start_app.ps1
```

The launcher resolves files from its own location, accepts paths with spaces,
selects an available port, and binds only `127.0.0.1`. Stop with `Ctrl+C` or by
closing the launcher window. A clean stop must release its process and port.

## Credential storage

```powershell
.\configure_api_keys.ps1 -Mode Status
```

The helper attempts the compatible Windows user environment store and always
supports a Windows DPAPI current-user encrypted fallback under
`data/private/secrets`. The update runner decrypts a key only into its child
process environment. Never print or record a key value.

DPAPI credentials are tied to the Windows account and installation. They are
not portable backups; re-enter keys after a Windows reinstall or user change.

## Manual update

```powershell
.\run_data_update.ps1
```

The runner obtains a single-instance mutex, backs up the last-known-good
canonical/ranking/read-model/report files, imports protected credentials,
executes the Provider pipeline, writes a private audit log, and returns the real
exit code.

Normal acquisition is bounded and resumable:

- J-Quants: maximum 5 calls/minute, 13-second interval, 84-day expected delay;
- targeted history: maximum 5 incomplete companies per automatic run;
- EDINET: bounded lookback/archive limits;
- retries: bounded; no infinite loop;
- failure: preserve last-known-good facts and record a warning;
- missing: do not substitute zero or sample data.

## Automatic update

`Install-Automatic-Update.cmd` registers `DividendOS Data Update` for 06:30
daily as the current limited interactive Windows user. It runs only while that
user is logged on, starts missed work when possible, ignores overlapping runs,
and has a two-hour execution limit.

Check status:

```powershell
Get-ScheduledTask -TaskName "DividendOS Data Update"
Get-ScheduledTaskInfo -TaskName "DividendOS Data Update"
```

Remove only when intentionally disabling automation:

```powershell
.\install_automatic_update.ps1 -Uninstall
```

## Ranking and price basis

Evaluation Formula v2 uses only J-Quants `price-unadjusted:` records at or
before `as_of - 84 days`. The UI price is selected by the exact
`latest_price_date` stored by the evaluation. Legacy adjusted prices must not be
shown as the evaluated current price.

Only confirmed Hard Exclusions remove a company. Unknown evidence remains in
the unified ranking as `要確認`. Risk never changes Company Quality or Buying
Opportunity; high/critical confirmed Risk produces `投資保留`.

## Recovery

Backups are under `data/private/backups`. To recover:

1. stop manual and automatic updates;
2. preserve the failing report and log;
3. choose the last verified timestamped backup;
4. copy its canonical, ranking, read model, and report to the documented
   destinations;
5. run tests and a network-skipped update smoke test;
6. record the incident before re-enabling the task.

Never delete the canonical store because one Provider is unavailable.

## Encrypted investor workspace

The browser stores holdings and watchlist records only in an AES-256-GCM
authenticated encrypted envelope. The key is derived with PBKDF2-SHA-256 and is
kept only for the unlocked session. Export an encrypted backup after material
changes. Clearing browser data without that backup is irreversible.

Annual dividend income uses available per-share dividend facts and keeps
currencies separate. Missing dividend data remains unavailable and is excluded
from the KPI rather than treated as zero.

## Validation

```powershell
python -m unittest discover -s tests -v
node --test tests\js\*.test.mjs
python scripts\validate_data.py
python scripts\build_site.py
powershell.exe -NoProfile -ExecutionPolicy Bypass `
  -File .\tests\windows\test_start_app.ps1
```

The public build must contain neither `data/private` nor
`data/companies.json`. Current evidence is recorded in
`FINAL_VALIDATION_2025-11-08.md`.

## Known limits

- Free-plan prices are delayed and are not current quotes.
- Hard Exclusion and qualitative risk evidence is incomplete.
- Dedicated dividend and detailed-financial J-Quants endpoints are not in the
  current entitlement.
- Full EDINET XBRL and corporate-action normalization is incomplete.
- Point-in-time backtest, tax, FX, and special-dividend conventions remain
  unapproved.
- Public real-data hosting is blocked by OQ-0022.
