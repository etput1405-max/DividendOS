# Release Notes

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
