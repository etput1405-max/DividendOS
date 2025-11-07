function finiteNonNegative(value) {
  if (value === null || value === undefined || value === "") return null;
  const parsed = Number(value);
  return Number.isFinite(parsed) && parsed >= 0 ? parsed : null;
}

function requiredText(value) {
  const text = String(value ?? "").trim();
  return text || null;
}

export function normalizeHolding(input, now = new Date().toISOString()) {
  const ticker = requiredText(input?.ticker);
  const name = requiredText(input?.name);
  const currency = requiredText(input?.currency)?.toUpperCase() ?? null;
  const shares = finiteNonNegative(input?.shares);
  const averageCost = finiteNonNegative(input?.average_cost);
  const annualDividend = finiteNonNegative(input?.annual_dividend_per_share);
  const errors = [];
  if (!ticker) errors.push("ticker");
  if (!name) errors.push("name");
  if (!currency || !/^[A-Z]{3}$/.test(currency)) errors.push("currency");
  if (shares === null) errors.push("shares");
  if (averageCost === null) errors.push("average_cost");
  if (annualDividend === null) errors.push("annual_dividend_per_share");
  if (errors.length) {
    const error = new TypeError(`Invalid holding fields: ${errors.join(", ")}`);
    error.fields = errors;
    throw error;
  }
  return Object.freeze({
    id: requiredText(input?.id) ?? globalThis.crypto.randomUUID(),
    ticker,
    name,
    currency,
    shares,
    average_cost: averageCost,
    annual_dividend_per_share: annualDividend,
    note: String(input?.note ?? "").trim(),
    updated_at: now,
  });
}

export function calculatePortfolio(holdings) {
  const byCurrency = new Map();
  const warnings = [];
  for (const holding of holdings ?? []) {
    let normalized;
    try {
      normalized = normalizeHolding(holding, holding?.updated_at);
    } catch (error) {
      warnings.push({
        code: "invalid_holding",
        holding_id: holding?.id ?? null,
        message: error.message,
      });
      continue;
    }
    const bucket = byCurrency.get(normalized.currency) ?? {
      currency: normalized.currency,
      annual_dividend_income: 0,
      invested_capital: 0,
      position_count: 0,
      yield_on_cost: null,
    };
    bucket.annual_dividend_income +=
      normalized.shares * normalized.annual_dividend_per_share;
    bucket.invested_capital += normalized.shares * normalized.average_cost;
    bucket.position_count += 1;
    byCurrency.set(normalized.currency, bucket);
  }
  const currencies = [...byCurrency.values()]
    .map((bucket) => Object.freeze({
      ...bucket,
      yield_on_cost: bucket.invested_capital > 0
        ? bucket.annual_dividend_income / bucket.invested_capital
        : null,
    }))
    .sort((left, right) => left.currency.localeCompare(right.currency));
  return Object.freeze({
    currencies: Object.freeze(currencies),
    holding_count: currencies.reduce((sum, item) => sum + item.position_count, 0),
    warnings: Object.freeze(warnings),
  });
}

function parseCsvRows(text) {
  const rows = [];
  let row = [];
  let field = "";
  let quoted = false;
  for (let index = 0; index < text.length; index += 1) {
    const char = text[index];
    const next = text[index + 1];
    if (quoted && char === '"' && next === '"') {
      field += '"';
      index += 1;
    } else if (char === '"') {
      quoted = !quoted;
    } else if (char === "," && !quoted) {
      row.push(field);
      field = "";
    } else if ((char === "\n" || char === "\r") && !quoted) {
      if (char === "\r" && next === "\n") index += 1;
      row.push(field);
      if (row.some((value) => value.trim() !== "")) rows.push(row);
      row = [];
      field = "";
    } else {
      field += char;
    }
  }
  row.push(field);
  if (row.some((value) => value.trim() !== "")) rows.push(row);
  if (quoted) throw new TypeError("CSVの引用符が閉じられていません");
  return rows;
}

export function parseHoldingsCsv(text, now = new Date().toISOString()) {
  const rows = parseCsvRows(String(text ?? "").replace(/^\uFEFF/, ""));
  if (rows.length < 2) throw new TypeError("CSVにデータ行がありません");
  const headers = rows[0].map((header) => header.trim());
  const required = [
    "ticker",
    "name",
    "currency",
    "shares",
    "average_cost",
    "annual_dividend_per_share",
  ];
  const missing = required.filter((header) => !headers.includes(header));
  if (missing.length) {
    throw new TypeError(`CSVの必須列がありません: ${missing.join(", ")}`);
  }
  return rows.slice(1).map((row, index) => {
    const record = Object.fromEntries(headers.map((header, column) => [header, row[column] ?? ""]));
    try {
      return normalizeHolding(record, now);
    } catch (error) {
      throw new TypeError(`CSV ${index + 2}行目: ${error.message}`);
    }
  });
}

function quoteCsv(value) {
  const text = String(value ?? "");
  return /[",\r\n]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
}

export function holdingsToCsv(holdings) {
  const headers = [
    "ticker",
    "name",
    "currency",
    "shares",
    "average_cost",
    "annual_dividend_per_share",
    "note",
  ];
  const lines = [headers.join(",")];
  for (const holding of holdings ?? []) {
    lines.push(headers.map((header) => quoteCsv(holding?.[header])).join(","));
  }
  return `${lines.join("\r\n")}\r\n`;
}

