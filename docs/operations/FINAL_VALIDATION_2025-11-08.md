# DividendOS 0.5.0 Final Validation

Validation date: 2025-11-08 JST  
Rule version: `dividendos-evaluation-v2.0.0`  
Profile: private local real-data v1

## Result summary

| Area | Result |
|---|---|
| Credential status | PASS — J-Quants and EDINET configured |
| Live API capability audit | PASS within recorded entitlement |
| Private canonical data | PASS — 4,418 companies preserved |
| Real-data ranking | PASS — 15 ranked companies |
| Price basis | PASS — unadjusted, 2025-08-15, 85-day delay |
| Python tests | PASS — 97, 0 failures, 1 explicit sandbox skip |
| JavaScript tests | PASS — 16, 0 failures |
| Windows launcher | PASS — 42 assertions |
| Public-data validation | PASS |
| Python compile check | PASS |
| Pages build | PASS — 14 files |
| Portable ZIP | PASS — 83 files, forbidden entries 0 |
| Desktop browser | PASS |
| 390px mobile browser | PASS |
| Browser warnings/errors | PASS — 0 observed |
| Daily update task | PASS — manual production run exit 0; daily 06:30 retained |
| Hosted CI | PASS — PR and main runs succeeded |
| Hosted Pages | PASS — public data-empty shell deployed and smoke-tested |

## Live data verification

The authenticated audit verified official J-Quants master, unadjusted daily
price, and financial-summary endpoints. Plan-dependent cash-dividend and
financial-detail endpoints were denied and remain unavailable. EDINET document
list authentication succeeded. Credential and record values were not emitted
by the audit.

A bounded two-batch refresh initially acquired 1,701 unadjusted price
observations for seven ranking candidates. Two subsequent five-company
automatic-update batches expanded sufficient ranking coverage to 15 companies.
No full-market or full-period backfill was run.

## Ranking verification

The final private read model reports:

- 4,418 companies evaluated;
- 15 companies ranked;
- Investment Priority Index range 40.8–71.1;
- Company Quality and Buying Opportunity shown separately;
- all 15 labeled `要確認` because primary Hard Exclusion evidence remains
  partly unresolved;
- 14 carry high data confidence and one carries medium confidence;
- missing forecast yields remain `未取得` and are not zero-filled;
- all displayed prices dated 2025-08-15 with an 85-day delay.

The browser displayed ranking, filters, data-confidence labels, price basis,
Company Detail, score evidence, own-history theoretical range, dividend
history, independent Risk, Hard Exclusion status, and source/freshness data.

## Critical defect corrected during validation

Legacy canonical records used retroactively adjusted prices while dividend,
EPS, and BPS facts were on their historical share basis. This created
impossible yields. ADR-0019 now requires unadjusted point-in-time prices, and
the read model selects the exact price date used by evaluation. A regression
test proves that a newer rejected legacy price cannot reappear in the UI.

## Browser verification

Desktop and 390×844 responsive layouts loaded real ranking data. The first row
opened Company Detail and displayed a consistent price, valuation range,
600/400 breakdown, dividend history, Risk, exclusion evidence, and sources.
No browser warning or error was observed.

The public `/dist/` profile loaded with zero companies and explicitly stated
that public real data is unavailable. This is expected and proves that licensed
or private records were not substituted by demo data.

Service Worker paths, scope-relative URL construction, cache targets, manifest,
and GitHub Pages subpath behavior passed JavaScript tests. The in-app browser
does not expose the Service Worker API, so runtime registration is marked
unconfirmed rather than assumed.

## Security verification

- API key values were not printed or included in source, logs, reports, ZIP, or
  Pages output.
- User-environment write restrictions were handled with DPAPI current-user
  encrypted storage.
- Vault tests verified PBKDF2-SHA-256, AES-256-GCM round-trip, absence of
  holding plaintext in ciphertext, and failure without partial data for a wrong
  passphrase.
- The browser profile used for the final smoke test had no created vault;
  browser storage was not inspected.
- The public builder's allowlist and secret checks passed.

## Operations verification

The Windows launcher passed wrapper, extraction guidance, paths with spaces,
automatic and occupied-port behavior, loopback-only binding, index/JS/CSS/
manifest/icon MIME types, 404, non-fatal browser launch failure, controlled
stop, exit code, and port release tests.

The portable archive
`DividendOS-Windows-Portable-v0.5.0-2025-11-08.zip` was extracted under a path
containing Japanese text and a space. From that extracted copy, index, JS, CSS,
manifest, icon, and Service Worker returned HTTP 200 with correct MIME types;
an absent file returned 404; controlled stop returned exit code 0 and released
the selected port. The ZIP contains 83 files and no `.git`, `data/private`,
`dist`, cache, bytecode, nested ZIP, or secret file.

The final SHA-256 is stored in the companion `.zip.sha256.txt` artifact so the
archive does not contain a self-referential checksum.

The owner-scoped scheduled task `DividendOS Data Update` was registered for
daily 06:30 execution while the user is logged on. The registered action was
manually triggered at 22:08 and completed at 22:11 with exit code 0. It created
backup `20251108-220806`, preserved 4,418 evaluated companies, and expanded the
ranking from 7 to 11 companies. A corrective run after the point-in-time master
fix completed at 22:31 with exit code 0 and expanded the ranking to 15. The next
automatic trigger remains 2025-11-09 06:30 JST.

An isolated no-provider update reproduced CI's safe degradation behavior. A
local full-corpus update attempt was stopped at the 120-second test boundary;
the last-known-good data remained intact. The production task has a two-hour
limit and bounded five-company acquisition batches. The production action is
now verified as restartable, backed up before mutation, and successful with
explicit warnings for unavailable Provider datasets.

## Weekend company-master point-in-time correction

The first production task run exposed a future-dated J-Quants company master:
the 2025-11-08 weekend query returned 2025-11-10 rows. Although company names
did not directly determine scores, accepting those records would violate the
no-lookahead boundary. The Provider now rejects future-dated master responses
and performs a configured, paced backward lookup without rewriting the source
date. The live corrective run accepted 4,416 rows dated 2025-11-07 and two
older valid rows; future company rows are now zero.

All 15 ranked evaluations use financial disclosures no later than 2025-11-08
and prices no later than the free-plan cutoff. Their displayed price date is
2025-08-15. The canonical cache may retain later disclosures for a later
evaluation date, but evaluation and read-model selectors exclude them until
their disclosure date is in scope.

## Hosted release verification

Pull request [#1](https://github.com/etput1405-max/DividendOS/pull/1) passed the
hosted CI workflow and was merged to `main` through the required PR path. The
post-merge CI run also succeeded. GitHub Pages was enabled with GitHub Actions
as its build source, and both the Pages build and deploy jobs succeeded.

The public site at
<https://etput1405-max.github.io/DividendOS/> was then requested directly.
HTML, JavaScript, CSS, manifest, Service Worker, and public application-status
JSON each returned HTTP 200 with appropriate content types. Headless Chrome
rendered the application successfully and reported no severe JavaScript error
indicator. The deployed application-status remains data-empty as required by
ADR-0010; no Provider record, API key, holding, private log, or backup is
published.

## Remaining constraints

- J-Quants/EDINET real-data publication permission is not approved; Pages must
  stay data-empty under ADR-0010 and OQ-0022.
- Formal point-in-time backtest, tax/FX conventions, full corporate actions,
  and comprehensive qualitative risk evidence remain incomplete.

## Verdict

DividendOS 0.5.0 is verified for private local real-data operation within the
explicit free-plan and evidence limits. Its data-empty public shell is also
verified as hosted production at the recorded URL. It is not a hosted public
real-data service; that status remains prohibited until OQ-0022 and publication
rights are resolved.
