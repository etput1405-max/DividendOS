# Security and Privacy Baseline

Status: Approved baseline  
Knowledge Quality Level: Stable  
Owner: Security Owner

## Current decision

- Public Pages artifacts contain no credentials or private portfolio data.
- Secrets belong only in least-privilege CI secret storage and must never be
  written to frontend assets, generated JSON, or logs.
- Portfolio holdings are sensitive financial data. ADR-0010 permits an
  encrypted browser-local vault for the private local profile only.
- AI receives only an allowlisted projection after privacy review.
- Data licenses and redistribution rights are security/operational release gates.

## Current verified limitations

- The encrypted local vault does not protect an unlocked session from a
  compromised device, browser, extension, or same-origin script.
- Password recovery and synchronized backup do not exist.
- Pages publication uses an allowlisted `dist/` artifact.
- GitHub Action references use version tags rather than immutable commit SHAs.
- A formal threat model, retention schedule, incident process, and recovery
  policy do not yet exist.

## Required future validation

Secret scanning, dependency/action supply-chain review, artifact allowlisting,
privacy data-flow review, encrypted backup/restore testing, Content Security
Policy validation, and incident response exercises.

## Open Questions

OQ-0009, OQ-0010, and OQ-0017. ADR-0010 resolves the current storage topology
part of OQ-0007; future sync/backend questions require a new ADR.
