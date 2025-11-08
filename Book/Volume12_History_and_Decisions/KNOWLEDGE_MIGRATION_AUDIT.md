# Knowledge Migration Audit

Date: 2025-11-03  
Scope: Existing governance, docs, Book, ADRs, Decision Log, README, and related
specifications. Application code was read only for factual traceability.

## Migration decisions

| Previous source | Finding | Canonical destination | Treatment |
|---|---|---|---|
| `AGENTS.md` | Missing approved Constitution level and stop criteria | `AGENTS.md` | Updated |
| No Constitution | Investment purpose distributed across Bible and chat request | Volume 01 Investment Constitution | Created as SSOT |
| `docs/DIVIDENDOS_DESIGN_BIBLE.md` | Correct principles; missing Constitution relationship and expanded risk/data flow | Same path | Updated; remains product SSOT |
| `docs/ARCHITECTURE.md` | Duplicates formal architecture at lower detail | Formal Architecture Specification | Marked Deprecated pointer; historical body retained |
| Architecture Specification | Correct baseline; missing Constitution level and explicit validation/derived stages | Same path | Updated |
| Old Volume naming | Did not match approved knowledge taxonomy | New 12-Volume paths | Moved; content preserved and integrated |
| `Book/OPEN_QUESTIONS.md` | Questions lacked required decision fields | Same path | Expanded as canonical register |
| ADR-0001..0003 | Covered many topics but lacked uniform Risk/Related sections | Same records in moved History path | Updated without deleting decisions |
| Decision Log | Correct but missing newly approved governance decisions | Same moved path | Appended |
| No Requirements Registry | Invariants not assigned stable IDs | Volume 03 registry | Created |
| No Traceability Matrix | Claims not mapped to implementation/test status | Book matrix | Created |
| `docs/ROADMAP.md` and Volume 11 | Some roadmap duplication | `docs/ROADMAP.md` | Designated SSOT; Volume 11 links and contextualizes |
| `docs/DESIGN_BIBLE.md` | Compatibility pointer only | Formal Design Bible | Retained as pointer |

## Resolved contradictions

1. Authority hierarchy: resolved by approved nine-level order.
2. “Design Bible highest” language: superseded by Constitution-aware hierarchy.
3. Volume taxonomy: migrated to approved names.
4. Hard Exclusion pipeline placement: formal architecture now explicitly places
   it before eligibility and score publication.

## Unresolved matters

No unresolvable conflict exists among approved governing documents. Investment
formulas, data sources, sector models, tax/FX, portfolio privacy, and backtest
rules remain Open Questions rather than inferred decisions.

## Duplicate and deprecation policy

- `docs/ARCHITECTURE.md` is Deprecated, not deleted.
- `docs/DESIGN_BIBLE.md` remains a compatibility pointer.
- `docs/SCORING.md` remains the canonical current scoring contract under the
  Constitution and Design Bible.
- No important historical content was deleted.

## Proposed future archive

After Git history is available and inbound links are verified, the retained
historical body in `docs/ARCHITECTURE.md` may move to a History archive. No
deletion is proposed until that condition is met.
