# Volume 09 — Infrastructure and Operations

## Chapter 1 — Delivery

### Section

Current delivery uses GitHub Pages for static assets and GitHub Actions for
validation, tests, data-update PRs, and deployment.

## Chapter 2 — Git governance

### Section

Direct pushes to `main` are prohibited. Pull Requests and required CI checks
must be enforced with repository rulesets.

## Reference

- `.github/workflows/`
- GitHub settings runbook: TBD

## Appendix

Production publication should eventually use an allowlisted `dist/` artifact,
not the entire repository.

## Examples

A scheduled update opens a PR; it does not silently replace production data.

## FAQ

**Can workflows enforce branch protection alone?**  
No. Repository administration must configure rulesets.

## Decision

GitHub Pages/Actions remain the deployment baseline.

## Open Questions

Action SHA-pinning policy, environments, approvals, rollback, Pages plan,
freshness SLA, and disaster recovery are TBD.
