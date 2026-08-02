# Release Notes

## DividendOS 0.5.0 private-real v1 — 2025-11-08

- Replaced the zero-result ranking gate with a unified, confidence-labeled
  ranking: confirmed Hard Exclusions remove a company; unknown evidence keeps
  it visible as `要確認`.
- Froze Evaluation Formula v2 at Company Quality 600, Buying Opportunity 400,
  display-only Investment Priority Index 0–100, independent Risk, and
  Hard-Exclusion-first precedence.
- Live-verified J-Quants company master, unadjusted daily prices, financial
  summaries, denied plan-dependent endpoints, and EDINET document lists without
  printing credential or record values.
- Performed a bounded unadjusted-price refresh for seven ranking candidates and
  generated seven real-company ranking records from 4,418 evaluations.
- Fixed a critical split/share-basis defect by rejecting retroactively adjusted
  prices and pinning displayed price to the exact evaluation price date.
- Added DPAPI current-user encrypted API-key fallback for managed Windows
  environments that reject user environment-variable writes.
- Registered the Windows daily update task for 06:30 under the project owner's
  limited interactive account.
- Verified desktop and 390px mobile Ranking, Company Detail, missing values,
  85-day delayed price labeling, and zero browser console warnings/errors.
- Verified 96 Python tests (one explicit DPAPI sandbox skip), 16 JavaScript
  tests, 42 Windows launcher assertions, and a 14-file Pages build.
- Passed hosted CI on the release PR and `main`, then deployed and smoke-tested
  the data-empty public shell at
  <https://etput1405-max.github.io/DividendOS/>.
- Verified the registered Windows update action with two bounded live runs,
  both exit code 0; ranking coverage expanded from 7 to 15 companies.
- Rejected a weekend J-Quants master response dated after evaluation `as_of`,
  added a paced backward lookup, and live-verified zero future company rows.

This release is operational for private local use with the recorded data and
evidence limits. It does not authorize public redistribution of Provider data,
does not claim current free-plan prices, and does not enable the unapproved
point-in-time backtest. The hosted public shell is operational, while the
real-data application remains private-local by design.

## DividendOS 0.3.0 foundation-local — 2025-11-05

- Added the responsive local application surfaces for Dashboard, Ranking,
  Company Detail, encrypted Portfolio, encrypted Watchlist, Coverage, Settings,
  and the deliberately blocked Backtest.
- Implemented the ADR-0010 browser-local encrypted workspace using
  PBKDF2-SHA-256 and AES-256-GCM, including lock, encrypted backup/restore, and
  irreversible local deletion.
- Added the PWA manifest, Service Worker, relative GitHub Pages paths, and
  allowlisted public build inputs.
- Added deterministic JavaScript tests for score separation, eligibility,
  coverage, portfolio, CSV, vault encryption, and PWA references.
- Added the Windows PowerShell 5.1 `TcpListener` launcher, double-click command
  wrapper, and an isolated launcher regression suite.
- Verified 42 launcher assertions and 14 JavaScript tests on 2025-11-05.
- Added explicit detection and recovery instructions when a user tries to run
  the command wrapper directly from Windows ZIP Preview without extracting the
  complete application.
- Recorded the exact verified and unverified evidence in
  `docs/operations/FINAL_VALIDATION_2025-11-05.md`.
- Preserved all unresolved production score, Risk, Hard Exclusion, data-rights,
  and backtest decisions as blocked or TBD.

This release is accepted for documented local use. It is not Production v1.0,
a live-data service, a formal investment recommendation engine, or a validated
backtest.

## Knowledge Foundation 2.0 — 2025-11-03

- Approved the nine-level specification hierarchy.
- Added the Investment Constitution.
- Reorganized the Book into the approved 12-Volume taxonomy.
- Added Requirements Registry, Product Areas, Traceability Matrix, and expanded
  Open Questions.
- Expanded ADR coverage and Decision Log.
- No application functionality or scoring formula was added.

Software release tags and the long-term semantic versioning policy remain TBD.
