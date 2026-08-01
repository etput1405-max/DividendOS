# ADR-0007 — Private provider processing and publication boundary

- Status: Accepted interim
- Date: 2025-11-03
- Deciders: Chief Data Architect, Security Lead, Release Manager

## Context

Production requires licensed Japanese equity data. Official J-Quants material
describes the service as personal/private use and prohibits third-party data
distribution and application provision without a separate arrangement.
Credentials and explicit derived-data publication permission are unavailable.

## Decision

Implement provider adapters and processing as private boundaries. Raw,
normalized, and licensed derived records are private-by-default and excluded
from public Pages. Only fixtures, methodology, and an explicitly allowlisted
dataset proven publishable may enter a public artifact.

J-Quants remains the primary candidate. The adapter supports secret-only
authentication and fails clearly when the official client or credentials are
absent. It does not silently fall back to scraping.

## Rationale

This permits reversible engineering progress without inferring redistribution
rights or exposing secrets. Data licensing is a release gate, not a footnote.

## Alternatives

- Publish J-Quants-derived JSON now: rejected; permission is not established.
- Scrape unofficial finance sites: rejected as a production primary source.
- Stop all engineering: rejected because provider-neutral boundaries and
  fixture tests can progress safely.

## Consequences

Public Pages cannot display live provider records until permission is confirmed.
Private operation may later use an approved credential and plan. Publication
requires an allowlist and separate artifact build.

## Risks

The official API/client can change. Private artifacts may leak through workflow
misconfiguration. Derived information may still be restricted.

## Reconsideration Conditions

Written provider terms or approval establish the intended public/private scope,
or a different licensed provider is approved.

## Related Requirements

DATA-REQ-002, DATA-REQ-003, SEC-REQ-001, OPS-REQ-001.

## Related Documents

Data License Register, Architecture Specification, Production Readiness Report.
