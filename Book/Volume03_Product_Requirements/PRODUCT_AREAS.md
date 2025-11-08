# Product Areas

No feature implementation is authorized by this inventory.

| Area | Purpose and user value | Required data | Dependencies | Approved requirement | Open questions | Priority |
|---|---|---|---|---|---|---|
| Dashboard | Show income-first portfolio state and urgent exceptions | Published KPIs, risks, exclusions, freshness | Portfolio, Data Quality | KPI-REQ-001 | KPI convention | Foundation |
| Ranking | Compare eligible companies without hiding dimensions | Scores, eligibility, risk, provenance | Scoring, Risk | SCORE-REQ-003, RISK-REQ-002 | Default ordering | Next after methodology |
| Company Detail | Explain evidence and history for one company | Financials, dividends, valuations, audit trail | Data, Scoring | AUDIT-REQ-001 | Detail contract | High |
| Watchlist | Monitor candidates and changes | Security IDs, observations, alerts | Coverage, Risk | TBD | Alert policy | Medium |
| Portfolio | Track holdings and dividend-income growth | Private holdings, dividends, FX, tax convention | Security, KPI | KPI-REQ-001 | OQ-0006, OQ-0007 | High |
| Dividend Calendar | Show expected and received income by month | Ex/pay dates, forecasts, actual payments | Portfolio, Data | TBD | Forecast source | Medium |
| Dividend Forecast | Attribute future income growth | Holdings, forecasts, scenarios | Portfolio | KPI-REQ-001 | Forecast confidence | Medium |
| Backtest | Validate rules with point-in-time evidence | Historical universe, events, costs, rules | Data, Scoring | REPRO-REQ-001 | OQ-0008 | Later |
| Coverage | Disclose supported securities and missing data | Universe, support state, freshness | Data Quality | DATA-REQ-001 | Asset classes | High |
| Risk Monitoring | Surface changing warnings without score mutation | Risk evidence and history | Risk Engine | RISK-REQ-001 | OQ-0004 | High |
| Data Quality | Expose provenance, staleness, validation, failures | Pipeline metadata | All data consumers | DATA-REQ-001 | Quality thresholds | High |
| Settings | Manage non-policy user preferences | Local preferences | UI | TBD | Persistence model | Later |
| Import / Export | Preserve portability and reproducibility | Versioned JSON/CSV contracts | Data, Portfolio | REPRO-REQ-001 | Privacy/export format | Medium |
| Audit Trail | Reconstruct each evaluation and change | Inputs, versions, results, decisions | All evaluators | AUDIT-REQ-001 | Retention | High |
| Release / Build Information | Identify deployed code/data/rule versions | Build manifest | Operations | REPRO-REQ-001 | Version scheme | Medium |
| PWA / Offline | Improve daily resilience and privacy | Allowlisted static cache | UI, Security | TBD | Cache freshness/security | Later |
