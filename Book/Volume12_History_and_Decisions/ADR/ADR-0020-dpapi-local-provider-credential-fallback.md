# ADR-0020: DPAPI local provider credential fallback

- Status: Accepted
- Date: 2025-11-08

## Context

DividendOS originally persisted provider API keys only as Windows user
environment variables. A managed Windows environment can deny writes to that
registry-backed store. Provider credentials must not be committed, logged,
embedded in public artifacts, or stored as plaintext.

## Decision

The Windows configuration helper stores each provider key with Windows Data
Protection API (DPAPI), scoped to the current Windows user, under the git-ignored
`data/private/secrets` directory. It also attempts the existing user environment
variable write for compatibility. The update launcher imports a protected value
into its child process environment only for the lifetime of that update.

Status checks validate the protected value without printing it. Setup is not
reported as successful unless either supported store can be verified.

## Alternatives

- Require administrator rights: rejected because daily private updates must not
  require elevation.
- Store keys in a plaintext `.env` file: rejected because accidental disclosure
  risk is higher.
- Introduce an external secret manager: deferred because it adds an account,
  dependency, and operational cost unnecessary for local v1.

## Consequences

- Protected files can be decrypted only by the same Windows user on the same
  Windows installation and are not portable backups.
- A reinstalled PC requires the owner to enter keys again.
- Cross-platform and CI operation continues to use process environment variables
  or the hosting platform secret store.
