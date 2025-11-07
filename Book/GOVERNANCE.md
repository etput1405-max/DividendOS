# Book governance

Important documents use the YAML metadata format in
`TEMPLATES/DOCUMENT_TEMPLATE.md`. `knowledge_quality_level` is one of Draft,
Experimental, Stable, Deprecated, or Historical.

ADRs use the stable ADR template rather than YAML front matter. Requirements and
Open Questions use their dedicated templates. Templates standardize records but
must not generate empty, content-free documents.

## Documentation-first rule

Design, specification, and decision records precede implementation. A pull
request that changes behavior without updating affected knowledge is incomplete.

## Change classes

- Mission or invariant: update Design Bible, Book, ADR, Decision Log, roadmap.
- Investment purpose or immutable principle: update Investment Constitution,
  Design Bible, Book, ADR, Decision Log, requirements, and traceability.
- Architecture: update architecture specification, Volume 04, ADR, Decision Log.
- Investment rule: update relevant Volume, rule specification, tests, Decision Log.
- Operational procedure: update relevant Volume and Decision Log when durable.
- Editorial correction: no ADR unless meaning changes.

## Review checklist

- Governing documents were read.
- Authority conflicts were checked.
- No TBD was silently converted into policy.
- References identify authoritative sources.
- Examples are labeled illustrative.
- Decisions include future change conditions.
- Open Questions were added or closed explicitly.
- History was preserved; records were not rewritten to hide prior decisions.

## Versioning

Documents use repository history as the primary audit trail. Major externally
consumed methodologies require explicit semantic versions; the detailed
versioning policy is TBD.

## Archival

Accepted ADRs are immutable except for status and links to superseding ADRs.
Decision Log entries are append-only. Incorrect entries receive corrections;
they are not silently deleted.
