# ADR-0010 — Encrypted browser-local investor workspace

- Status: Accepted
- Date: 2025-11-04
- Amended: 2025-11-05 by ADR-0012 and DL-0023
- Deciders: Project Owner, Chief Software Architect, Security Owner

## Context

DividendOS must operate without a recurring data-provider fee and must not place
portfolio holdings or private Provider output in a public GitHub Pages artifact.
GitHub Pages has no trusted runtime backend. Portfolio holdings are sensitive,
while the application still needs a durable, portable daily-use workspace.

Evaluation Formula v1 is now approved by ADR-0012. Tax/FX conventions and
point-in-time backtesting remain unresolved. A local workspace must not
manufacture those unresolved decisions.

## Decision

Adopt two explicit presentation profiles:

1. **Public methodology profile** — contains no synthetic or licensed company
   records and explicitly reports that private real data is unavailable.
2. **Private local workspace** — reads a private real-data projection and stores
   holdings and watchlist records in a
   versioned encrypted envelope in the browser. The encryption key is derived
   from a user passphrase and remains in memory only for the unlocked session.

The workspace uses Web Crypto PBKDF2-SHA-256 for key derivation and AES-256-GCM
for authenticated encryption. A random salt is created with each new vault;
each encrypted write uses a new random initialization vector. Cryptographic
parameters and storage-contract versions are configuration-driven.

The private workspace:

- makes no network request containing holdings or watchlist records;
- never adds private records to the public fixture or Pages build;
- calculates gross annual dividend income from available private Provider facts,
  never replaces an unavailable dividend with zero, and keeps currencies
  separate;
- provides encrypted backup export/import;
- supports explicit lock and irreversible local deletion;
- does not persist the passphrase or derived key;
- may display the deterministic ADR-0012 evaluation results but does not let
  portfolio input or AI mutate them;
- does not create tax, FX, or backtest results.

## Rationale

This preserves the zero-fee static architecture, gives the owner a useful daily
workspace, and materially reduces disclosure risk compared with plain browser
storage. Currency separation avoids inventing an FX policy. Keeping investment
engines outside the workspace prevents user-entered facts from being presented
as approved analysis.

## Alternatives

- Plain `localStorage`: rejected because holdings would be readable as clear
  text by anyone with browser-profile or device access.
- Private backend: rejected for the current baseline because it adds recurring
  operations, authentication, secret management, and a new trust boundary.
- Repository-encrypted portfolio file: rejected because key handling, Git
  history, and accidental publication risks are disproportionate.
- Session-only memory: rejected as the only option because it prevents durable
  daily operation and recoverable backup.

## Consequences

- The passphrase cannot be recovered by DividendOS.
- Clearing browser data without an encrypted backup loses the workspace.
- A malicious browser extension, compromised device, or script executing in the
  same origin while unlocked may still access decrypted values.
- The public site remains a data-empty methodology surface; the private
  workspace is the supported real-data and owner-data surface.
- A future backend or cross-device sync requires a new ADR and migration plan.

## Risks

- Weak passphrase: mitigate with minimum length and clear guidance.
- Data loss: mitigate with downloadable encrypted backups and tested restore.
- Same-origin script compromise: mitigate with no third-party scripts,
  restrictive Content Security Policy, and a public artifact allowlist.
- Stale user-entered dividends: expose update timestamps and coverage warnings.
- False precision: label the KPI as gross user-entered annual dividend and keep
  currencies separate.

## Reconsideration Conditions

Reconsider when approved multi-device sync, authenticated private hosting,
hardware-backed keys, or a materially stronger local persistence model becomes
an explicit requirement.

## Related Requirements

- KPI-REQ-001
- REPRO-REQ-001
- SEC-REQ-001
- OPS-REQ-002
- PORT-REQ-001
- UI-REQ-001

## Related Documents

- `docs/architecture/PRIVATE_LOCAL_APPLICATION_PROFILE.md`
- `docs/architecture/FREE_DATA_OPERATING_MODEL.md`
- `Book/Volume10_Quality_and_Testing/SECURITY_AND_PRIVACY.md`
- `Book/OPEN_QUESTIONS.md`
