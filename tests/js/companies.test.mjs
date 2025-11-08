import test from "node:test";
import assert from "node:assert/strict";
import {
  companyCoverage,
  isHardExcluded,
  priorityFor,
  productionRanking,
  rankEligible,
} from "../../assets/js/domain/companies.mjs";

const companies = [
  {
    ticker: "B",
    name: "B",
    company_quality: { total: 550 },
    buying_opportunity: { total: 200 },
    risk_engine: { level: "high" },
    hard_exclusions: [{ triggered: false }],
    market: { annual_dividend_per_share: 20 },
    explanation: "evidence",
  },
  {
    ticker: "A",
    name: "A",
    company_quality: { total: 300 },
    buying_opportunity: { total: 390 },
    risk_engine: { level: "low" },
    hard_exclusions: [{ triggered: false }],
    market: { annual_dividend_per_share: 10 },
    explanation: "evidence",
  },
  {
    ticker: "X",
    name: "X",
    company_quality: { total: 600 },
    buying_opportunity: { total: 400 },
    risk_engine: { level: "low" },
    hard_exclusions: [{ triggered: true }],
    market: { annual_dividend_per_share: 30 },
    explanation: "evidence",
  },
];

test("Hard Exclusion precedes every ranking score", () => {
  assert.equal(isHardExcluded(companies[2]), true);
  assert.deepEqual(
    rankEligible(companies, "company_quality").map((company) => company.ticker),
    ["B", "A"],
  );
});

test("Company Quality and Buying Opportunity rank independently", () => {
  assert.deepEqual(
    rankEligible(companies, "company_quality").map((company) => company.ticker),
    ["B", "A"],
  );
  assert.deepEqual(
    rankEligible(companies, "buying_opportunity").map((company) => company.ticker),
    ["A", "B"],
  );
});

test("risk state does not alter score order", () => {
  const before = structuredClone(companies);
  rankEligible(companies, "company_quality");
  assert.deepEqual(companies, before);
});

test("coverage reports missing data without inventing a value", () => {
  const coverage = companyCoverage({ ticker: "MISSING", name: "Missing" });
  assert.equal(coverage.checks.company_quality, false);
  assert.ok(coverage.missing.includes("company_quality"));
});

test("production ranking separates research candidates without weakening Hard Exclusion", () => {
  const candidates = [
    {
      ...companies[0],
      eligible: true,
      priority_index: 80,
      investment_state: "investment_hold",
      market: { ...companies[0].market, dividend_yield: 0.04 },
      valuation: { margin_of_safety: 0.2 },
      dividend_history: { consecutive_growth_years: 4 },
    },
    {
      ...companies[1],
      eligible: true,
      priority_index: 85,
      investment_state: "investment_candidate",
      market: { ...companies[1].market, dividend_yield: 0.03 },
      valuation: { margin_of_safety: 0.1 },
      dividend_history: { consecutive_growth_years: 6 },
    },
    {
      ...companies[2],
      eligible: false,
      priority_index: 100,
    },
    {
      ...companies[1],
      ticker: "C",
      eligible: true,
      priority_index: 90,
      investment_state: "evidence_required",
      market: { ...companies[1].market, dividend_yield: 0.05 },
      valuation: { margin_of_safety: 0.3 },
      dividend_history: { consecutive_growth_years: 7 },
    },
  ];
  assert.equal(priorityFor(candidates[0]), 80);
  assert.deepEqual(
    productionRanking(candidates).map((company) => company.ticker),
    ["C", "A", "B"],
  );
  assert.deepEqual(
    productionRanking(candidates, { state: "investment_candidate" })
      .map((company) => company.ticker),
    ["A"],
  );
  assert.deepEqual(
    productionRanking(candidates, { state: "evidence_required" })
      .map((company) => company.ticker),
    ["C"],
  );
  assert.deepEqual(
    productionRanking(candidates, { sortBy: "dividend_yield" })
      .map((company) => company.ticker),
    ["C", "B", "A"],
  );
  assert.deepEqual(
    productionRanking(candidates, { risk: "hold" })
      .map((company) => company.ticker),
    ["B"],
  );
});
