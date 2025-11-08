# DividendOS Runtime Architecture

The normative architecture is
[`DIVIDENDOS_SOFTWARE_ARCHITECTURE_AND_SPECIFICATION.md`](DIVIDENDOS_SOFTWARE_ARCHITECTURE_AND_SPECIFICATION.md).

## Private local flow

```text
J-Quants / EDINET / approved Web / owner CSV
                    |
              DataProvider
                    |
          provider normalizer
                    |
 Company / Price / Dividend / Financial / CorporateAction
                    |
       quality checks + semantic merge
                    |
 Evaluation Formula v1 + Risk + Hard Exclusion
                    |
  private ranking + private browser read model
                    |
         local loopback Web application
```

Analysis never imports a Provider. Every source crosses the canonical schema
boundary first.

GitHub Pages serves an explicit allowlist with the application shell and
`data/application-status.json`. The public status contains no company.
`data/private`, real company records, portfolio data, logs, and credentials are
excluded.

The browser vault stores portfolio and watchlist records as a versioned
PBKDF2-SHA-256/AES-256-GCM envelope. It never sends those records to a Provider
or public endpoint.
