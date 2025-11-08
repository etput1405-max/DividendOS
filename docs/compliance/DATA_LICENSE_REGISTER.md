# Data License Register

Review date: 2025-11-05  
Status: **Incomplete — public publication blocked**

This register records verified facts and unresolved permissions. Absence of a
prohibition is not permission.

## J-Quants API

- Provider: JPX Market Innovation & Research / Japan Exchange Group
- Intended audience: individual users
- Available data: listed-company master, adjusted/unadjusted prices, financial
  summaries, schedules, and plan-dependent datasets including dividends.
- Personal use: official site states personal/private use.
- Third-party application provision: official FAQ states that providing an
  application using the data is prohibited regardless of commercial or
  non-commercial purpose unless separately arranged.
- Raw redistribution: not approved.
- Derived-data public publication: **UNRESOLVED**; do not publish until written
  terms or provider confirmation explicitly permit the intended fields.
- Cache and retention: UNRESOLVED for the selected plan/terms.
- Attribution: UNRESOLVED.
- Current production decision: optional private personal-use processing only;
  master, adjusted daily prices, and financial summaries were live-verified on
  2025-11-05 without recording credential values or provider records.
- Official references:
  - https://www.jpx.co.jp/markets/other-data-services/j-quants-api/index.html
  - https://www.jpx.co.jp/corporate/news/news-releases/6020/20250822-01.html
  - https://jpx-jquants.com/
  - https://github.com/J-Quants/jquants-api-client-python

### Plan suitability for DividendOS

| Plan | Suitability | Architectural assessment |
|---|---|---|
| Free | Approved for private delayed local v1 with explicit limits | Supports a bounded two-year acquisition window, twelve-week-delayed prices, and summary financial data. It cannot be represented as current market data or complete ten-year valuation evidence. |
| Light | Rejected for Production v1 | Five years is shorter than the required ten-year valuation horizon. |
| Standard | Conditional hybrid option | Ten years of prices and summary financial information can support part of the valuation layer, but dividend information and detailed financial statements require separately approved primary sources and reconciliation. |
| Premium | Outside the current zero-fee target | The published plan table includes full available history, cash-dividend information, and detailed BS/PL data, but it has a recurring fee. |

Decision boundary:

- The Free plan is the approved zero-fee private local v1 foundation after the
  owner explicitly accepted its delayed/limited operating mode on 2025-11-06.
- Every price view must expose its basis date and delay; missing ten-year,
  dividend-detail, and corporate-action evidence remains missing rather than
  inferred.
- Paid J-Quants plans are outside the current zero-recurring-data-fee target.
- Standard may be adopted only after an approved hybrid-source design documents
  dividend, detailed financial-statement, point-in-time, corporate-action,
  licensing, and reconciliation behavior.
- No subscription purchase, credential setup, or provider-derived publication
  has been authorized by this document.
- The owner has independently configured an API key. This does not approve
  publication, identify the commercial plan, or remove field-level coverage
  requirements.

## Official EDINET API

- Provider: Financial Services Agency.
- Cost decision: approved for the zero-recurring-data-fee model, subject to the
  current official service specification and owner-issued API key.
- Intended use: private acquisition of filing lists and document archives.
- Authentication: `EDINET_API_KEY` environment secret only.
- Raw and normalized publication: not approved by default.
- Financial concept mapping: unresolved; filing acquisition is not permission
  to infer or score arbitrary XBRL concepts.
- Current production decision: approved private acquisition boundary; document
  list retrieval was live-verified on 2025-11-05. Complete XBRL fact
  normalization is not yet verified.
- Official references:
  - https://disclosure2dl.edinet-fsa.go.jp/guide/static/disclosure/WZEK0110.html
  - https://api-catalog.e-gov.go.jp/info/ja/apicatalog/view/33

## Owner-controlled CSV

- Provider: project owner.
- Cost decision: approved.
- Intended use: private import of lawfully obtained master, price, dividend,
  financial supplement, and corporate-action records.
- Rights: source-specific; owner control of a file does not prove a right to
  republish its contents.
- Publication: private by default.
- Current production decision: approved acquisition boundary; real source
  mappings and evidence remain OQ-0019.

## JPX / TDnet / Other Sources

No general permission is inferred from public accessibility. Dataset-specific
terms, download conditions, copyright, caching, and redistribution must be
recorded before implementation or publication.

## Yahoo! Finance Japan

- Automated scraping status: **PROHIBITED / NOT APPROVED**.
- Official evidence: Yahoo! Finance help states that programmatic automated
  acquisition of displayed stock prices and other data is prohibited and that
  reuse, reproduction, external distribution, and commercial use are
  prohibited.
- DividendOS decision: no scraper, unofficial wrapper, synthetic fallback, or
  indirect Yahoo endpoint may be used.
- Reference:
  - https://support.yahoo-net.jp/PccFinance/s/article/H000011276

## Allowlisted web evidence

Regulator, exchange, and issuer primary web material may be added only after
source-specific access, terms, retention, and private-use review. The registry
is default-deny. An allowlisted page supplies evidence with URL/document ID and
timestamps; absence of a page match never proves that a qualitative Hard
Exclusion is false.

The implemented web adapter accepts only HTTPS CSV or JSON. HTML scraping is
not supported. Each approved source must record the exact host, rights basis,
terms review date, field mapping, and provenance key in
`config/web_sources.json`. The allowlist is currently empty.

## Required Owner Action

The selected operating model is private local-first with zero recurring data
provider fees. The owner must confirm that both API keys report `Configured`,
run the initial private update, and install the current-user scheduled task.
Public Pages may contain methodology and a data-empty status only until each
real-data field has an approved publication basis.
