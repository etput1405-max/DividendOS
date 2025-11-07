# ADR-0013: Allowlisted web evidence only

- Status: Accepted
- Date: 2025-11-05
- Related: ADR-0007, ADR-0009

## Context

The owner requested lawful use of web information, including sites similar to
Yahoo! Finance. Yahoo! Finance's official help explicitly prohibits automated
acquisition/scraping of its displayed stock and other data and prohibits
reuse/redistribution. Using it would create a terms and operational risk.

## Decision

DividendOS may acquire web evidence only from an allowlisted source whose
official API, robots/access policy, terms, and intended private use have been
reviewed and recorded in the Data License Register.

Priority is:

1. official machine-readable API;
2. regulator/exchange primary disclosure;
3. issuer IR primary material with permitted access;
4. explicitly licensed secondary source.

Yahoo! Finance scraping is prohibited in DividendOS. Page accessibility is not
permission. Web evidence is provenance-bearing input; it cannot silently create
a score, exclusion, or `not_triggered` conclusion.

## Alternatives

- Scrape any public page: rejected because public access does not grant
  automated-use or redistribution rights.
- Use an unofficial Yahoo wrapper: rejected because it does not remove the
  underlying provider restriction.
- Avoid all web evidence: rejected because official issuer and regulator
  material is valuable when lawfully accessed.

## Consequences

The implemented `AllowlistedWebProvider` default-denies unreviewed websites and
accepts only HTTPS CSV or JSON. Each approved entry must record its rights
basis, terms review date, exact host, field mapping, and provenance key. HTML
scraping is outside this adapter. Adding a source requires a versioned license
record and parser tests. Yahoo! Finance is not a fallback for missing J-Quants
data.
