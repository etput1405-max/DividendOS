const DIMENSIONS = new Set(["company_quality", "buying_opportunity"]);

export function isHardExcluded(company) {
  return Array.isArray(company?.hard_exclusions)
    && company.hard_exclusions.some((rule) => rule?.triggered === true);
}

export function scoreFor(company, dimension) {
  if (!DIMENSIONS.has(dimension)) {
    throw new RangeError(`Unsupported ranking dimension: ${dimension}`);
  }
  const value = company?.[dimension]?.total;
  return Number.isFinite(value) ? value : null;
}

export function priorityFor(company) {
  const value = company?.priority_index;
  return Number.isFinite(value) ? value : null;
}

export function rankEligible(companies, dimension, direction = "desc") {
  if (!DIMENSIONS.has(dimension)) {
    throw new RangeError(`Unsupported ranking dimension: ${dimension}`);
  }
  const multiplier = direction === "asc" ? 1 : -1;
  return [...(companies ?? [])]
    .filter((company) => !isHardExcluded(company))
    .filter((company) => scoreFor(company, dimension) !== null)
    .sort((left, right) => {
      const scoreDifference =
        (scoreFor(left, dimension) - scoreFor(right, dimension)) * multiplier;
      if (scoreDifference !== 0) return scoreDifference;
      return String(left.ticker ?? "").localeCompare(String(right.ticker ?? ""), "ja");
    });
}

export function companyCoverage(company) {
  const checks = {
    identity: Boolean(company?.ticker && company?.name),
    company_quality: scoreFor(company, "company_quality") !== null,
    buying_opportunity: scoreFor(company, "buying_opportunity") !== null,
    risk: Boolean(company?.risk_engine?.level),
    hard_exclusion: Array.isArray(company?.hard_exclusions),
    dividend: Number.isFinite(company?.market?.annual_dividend_per_share),
    evidence: Boolean(company?.explanation),
  };
  const entries = Object.entries(checks);
  const available = entries.filter(([, present]) => present).length;
  return Object.freeze({
    checks: Object.freeze(checks),
    available,
    total: entries.length,
    ratio: entries.length ? available / entries.length : 0,
    missing: Object.freeze(entries.filter(([, present]) => !present).map(([key]) => key)),
  });
}

function sortableValue(company, sortBy) {
  const values = {
    priority_index: priorityFor(company),
    company_quality: scoreFor(company, "company_quality"),
    buying_opportunity: scoreFor(company, "buying_opportunity"),
    dividend_yield: company?.market?.dividend_yield,
    margin_of_safety: company?.valuation?.margin_of_safety,
    consecutive_growth_years: company?.dividend_history?.consecutive_growth_years,
    consecutive_non_decrease_years:
      company?.dividend_history?.consecutive_non_decrease_years,
  };
  const value = values[sortBy];
  return Number.isFinite(value) ? value : null;
}

export function productionRanking(companies, filters = {}) {
  const {
    search = "",
    sector = "all",
    risk = "all",
    state = "all",
    minimumYield = null,
    sortBy = "priority_index",
  } = filters;
  const needle = String(search).trim().toLocaleLowerCase("ja");
  const minimum = Number.isFinite(minimumYield) ? minimumYield : null;
  return [...(companies ?? [])]
    .filter((company) => company?.eligible === true)
    .filter((company) => !isHardExcluded(company))
    .filter((company) => priorityFor(company) !== null)
    .filter((company) => (
      !needle
      || `${company?.ticker ?? ""} ${company?.name ?? ""}`
        .toLocaleLowerCase("ja")
        .includes(needle)
    ))
    .filter((company) => sector === "all" || company?.sector === sector)
    .filter((company) => {
      if (risk === "all") return true;
      if (risk === "none") return company?.risk_engine?.level === "none_detected";
      if (risk === "present") return company?.risk_engine?.level !== "none_detected";
      if (risk === "hold") return company?.investment_state === "investment_hold";
      return true;
    })
    .filter((company) => {
      if (state === "all") return true;
      if (state === "formal") return company?.eligible === true;
      return company?.investment_state === state;
    })
    .filter((company) => (
      minimum === null
      || (
        Number.isFinite(company?.market?.dividend_yield)
        && company.market.dividend_yield >= minimum
      )
    ))
    .sort((left, right) => {
      const leftValue = sortableValue(left, sortBy);
      const rightValue = sortableValue(right, sortBy);
      if (leftValue === null && rightValue !== null) return 1;
      if (leftValue !== null && rightValue === null) return -1;
      if (leftValue !== null && rightValue !== null && leftValue !== rightValue) {
        return rightValue - leftValue;
      }
      const indexDifference = (priorityFor(right) ?? -1) - (priorityFor(left) ?? -1);
      if (indexDifference !== 0) return indexDifference;
      const qualityDifference =
        (scoreFor(right, "company_quality") ?? -1)
        - (scoreFor(left, "company_quality") ?? -1);
      if (qualityDifference !== 0) return qualityDifference;
      const opportunityDifference =
        (scoreFor(right, "buying_opportunity") ?? -1)
        - (scoreFor(left, "buying_opportunity") ?? -1);
      if (opportunityDifference !== 0) return opportunityDifference;
      return String(left.ticker ?? "").localeCompare(String(right.ticker ?? ""), "ja");
    });
}

export function exclusionReasons(company) {
  return (company?.hard_exclusions ?? [])
    .filter((rule) => rule?.triggered === true)
    .map((rule) => String(rule.reason || rule.rule || "理由未記録"));
}
