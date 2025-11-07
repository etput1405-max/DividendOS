import test from "node:test";
import assert from "node:assert/strict";
import {
  calculatePortfolio,
  holdingsToCsv,
  normalizeHolding,
  parseHoldingsCsv,
} from "../../assets/js/domain/portfolio.mjs";

const now = "2025-11-04T00:00:00.000Z";

test("annual dividend income is deterministic and currency separated", () => {
  const holdings = [
    normalizeHolding({
      id: "jpy",
      ticker: "1111",
      name: "JPY Company",
      currency: "JPY",
      shares: 100,
      average_cost: 1000,
      annual_dividend_per_share: 50,
    }, now),
    normalizeHolding({
      id: "usd",
      ticker: "US",
      name: "USD Company",
      currency: "USD",
      shares: 10,
      average_cost: 20,
      annual_dividend_per_share: 2,
    }, now),
  ];
  const first = calculatePortfolio(holdings);
  const second = calculatePortfolio(holdings);
  assert.deepEqual(first, second);
  assert.deepEqual(
    first.currencies.map((item) => [item.currency, item.annual_dividend_income]),
    [["JPY", 5000], ["USD", 20]],
  );
});

test("missing or invalid holding produces warning instead of a fake zero", () => {
  const result = calculatePortfolio([{ ticker: "BAD" }]);
  assert.equal(result.holding_count, 0);
  assert.equal(result.warnings[0].code, "invalid_holding");
});

test("canonical holdings CSV round-trips quoted fields", () => {
  const original = [normalizeHolding({
    id: "1",
    ticker: "1234",
    name: "Example, Inc.",
    currency: "JPY",
    shares: 12.5,
    average_cost: 900,
    annual_dividend_per_share: 36,
    note: 'say "hello"',
  }, now)];
  const csv = holdingsToCsv(original);
  const restored = parseHoldingsCsv(csv, now);
  assert.equal(restored[0].name, original[0].name);
  assert.equal(restored[0].note, original[0].note);
  assert.equal(restored[0].shares, original[0].shares);
});

