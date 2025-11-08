# Production v1.0 Release Checklist

All boxes must be checked with linked evidence. An unchecked item is a release blocker.

## Data and License

- [ ] Provider contract and operating mode approved.
- [ ] Data License Register completed with redistribution decisions.
- [ ] Live credentials configured in secret storage.
- [ ] Raw, provenance, normalized, derived, published, and quarantine stages verified.
- [ ] Data freshness and quality thresholds met.
- [ ] Last-known-good rollback demonstrated.

## Investment Evaluation

- [ ] Company Quality rule version approved and totals exactly 600 maximum.
- [ ] Buying Opportunity rule version approved and totals exactly 400 maximum.
- [ ] Score input separation verified.
- [ ] Risk has no score mutation path.
- [ ] Hard Exclusion precedes eligibility and recommendation.
- [ ] Recommendation categories and explanations are deterministic.
- [ ] Yield on Cost scenarios display assumptions and no guarantee.

## Validation

- [ ] Unit, integration, regression, snapshot, performance, and security tests pass.
- [ ] Walk-forward and out-of-sample validation completed.
- [ ] Sector and regime sensitivity recorded.
- [ ] Survivorship and look-ahead controls verified.
- [ ] Real-data E2E succeeds.
- [ ] Important metric calculations independently reconciled.

## Product

- [ ] Required v1 screens complete on desktop and mobile.
- [ ] Accessibility and keyboard checks pass.
- [ ] PWA/offline cache never misrepresents stale data as current.
- [ ] Portfolio data remains private and import validation passes.
- [ ] Methodology, data quality, build version, and disclaimer are visible.

## Operations and Security

- [ ] CI, daily update, deploy, rollback, alerts, and manual rerun verified.
- [ ] Pages artifact contains only allowlisted public files.
- [ ] Secret and dependency scans pass.
- [ ] Workflow permissions are least privilege.
- [ ] Runbook recovery drill passes.
- [ ] Post-deploy smoke test passes.

## Release Authorization

- [ ] Blocking Open Questions equal zero.
- [ ] Production Readiness Report is PASS.
- [ ] Release Manager signs GO decision.
- [ ] Release tag, commit, build ID, rule/config/schema versions recorded.
