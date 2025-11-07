# DividendOS Operations Runbook

Status: Private real-data v1 with known coverage limits  
Updated: 2025-11-05

## Operating boundary

DividendOS is private local-first. J-Quants, EDINET, owner CSV, derived
rankings, logs, portfolio records, and backups must not enter the GitHub Pages
artifact. Pages contains the application shell and a data-empty methodology
status only.

## First-time Windows setup

1. Run `Configure-API-Keys.cmd`.
2. Close and reopen existing application and PowerShell processes.
3. Run `Update-Data-Now.cmd`.
4. Review `data/private/reports/latest-update.json`.
5. Run `Install-Automatic-Update.cmd`.
6. Run `Start-DividendOS.cmd`.

The scheduled task runs daily at 06:30 as the current interactive Windows user.
It does not contain API keys in its task arguments. It runs only while that
user is logged on and uses user-scoped environment variables.

## Start and stop

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\start_app.ps1
```

The launcher binds only to `127.0.0.1`, resolves files from its own directory,
supports spaces in paths, and selects an available local port. Stop with
`Ctrl+C`. An explicit port is available through `-Port`.

Do not bind the private profile to a public interface.

## Secret status

```powershell
.\configure_api_keys.ps1 -Mode Status
```

Expected names are `JQUANTS_API_KEY` and `EDINET_API_KEY`. Never record their
values in source, JSON, logs, screenshots, task arguments, GitHub issues, or
artifacts.

## Update pipeline

```powershell
.\run_data_update.ps1
```

The runner:

1. acquires a single-instance mutex;
2. backs up the last-known-good canonical, ranking, read model, and report;
3. retains the newest 14 update backups;
4. runs the provider-neutral update;
5. appends a private log under `data/private/logs`;
6. returns the real update exit code.

The Python pipeline:

1. fetches each configured Provider independently;
2. converts only verified fields to canonical schemas;
3. merges current data before previous data;
4. treats same-provider revisions as expected and cross-provider conflicts as
   warnings;
5. preserves last-known-good data when a provider fails;
6. performs data-quality checks;
7. executes Evaluation Formula v1;
8. applies Hard Exclusion before ranking and keeps Risk independent;
9. writes a private browser read model.

Missing data is not zero-filled. A missing required input makes the affected
score not calculable.

## Provider failure policy

- Authentication: record failure, keep other Providers running, retain
  last-known-good data.
- Rate limit/transient error: bounded retry; do not retry forever.
- Malformed/schema drift: reject affected batch and record a warning.
- License uncertainty: do not acquire or publish.
- Web source: accept only approved HTTPS CSV/JSON entries in
  `config/web_sources.json`.
- Yahoo! Finance: prohibited source; never use an unofficial endpoint or wrapper.

## Recovery

Backups are stored in timestamped folders under `data/private/backups`. To
recover:

1. stop automatic and manual updates;
2. preserve the failing log and report;
3. choose the last verified backup;
4. copy its files back to their documented private destinations;
5. run validation and update with network Providers skipped;
6. record the incident before re-enabling the task.

Do not delete the canonical store merely because a Provider is temporarily
unavailable.

## Browser vault

Portfolio and watchlist data are stored in an AES-256-GCM encrypted browser
envelope. The passphrase and derived key are not persisted. Export an encrypted
backup after material changes. Clearing browser data without a backup is
irreversible.

When private real data contains an annual dividend, the app uses it for the
portfolio KPI. Missing dividends remain unavailable and do not become zero.
Currencies are not combined.

## Validation

```powershell
python scripts\validate_data.py
python -m unittest discover -s tests -v
python scripts\build_site.py
powershell.exe -NoProfile -ExecutionPolicy Bypass `
  -File .\tests\windows\test_start_app.ps1
```

```text
node --test tests/js/*.test.mjs
```

The public build must contain neither `data/private` nor `data/companies.json`.

## Current operational limits

- Current stored price coverage is one trading day.
- Current stored financial coverage is 108 disclosures.
- Dividend event and corporate-action histories are absent.
- EDINET XBRL document normalization is incomplete.
- Qualitative Hard Exclusion evidence coverage is incomplete.
- Formal ranking therefore has zero eligible companies.
- Browser smoke after the latest search-performance patch remains to be repeated.
- Hosted Actions and Pages deployment require a connected GitHub repository.
