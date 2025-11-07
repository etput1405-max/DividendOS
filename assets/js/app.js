import {
  companyCoverage,
  isHardExcluded,
  priorityFor,
  productionRanking,
} from "./domain/companies.mjs";
import {
  calculatePortfolio,
  normalizeHolding,
  parseHoldingsCsv,
} from "./domain/portfolio.mjs";
import { loadApplicationData } from "./infrastructure/repository.mjs";
import {
  createVaultSession,
  sealVault,
  unlockVault,
  validateEnvelope,
  VaultRepository,
} from "./infrastructure/vault.mjs";

const VIEW_NAMES = {
  dashboard: "配当収入",
  ranking: "投資判断ランキング",
  companies: "企業詳細",
  portfolio: "ポートフォリオ",
  watchlist: "ウォッチリスト",
  backtest: "バックテスト",
  coverage: "データ品質",
  settings: "設定",
};

const state = {
  dataset: null,
  scoring: null,
  config: null,
  repository: null,
  vaultSession: null,
  currentView: "ranking",
};

const ALERT_ACKNOWLEDGEMENT_KEY = "dividendos.alerts.ack.v1";
const METRIC_LABELS = {
  dividend_continuity_years: "連続配当年数",
  dividend_cagr: "配当成長率",
  dividend_no_cut_ratio: "非減配率",
  payout_ratio: "配当性向",
  fcf_payout_ratio: "FCF配当性向",
  forecast_payout_ratio: "予想配当性向",
  roe: "ROE",
  operating_margin: "営業利益率",
  net_margin: "純利益率",
  positive_eps_ratio: "黒字EPS比率",
  positive_cfo_ratio: "営業CF黒字比率",
  fcf_margin: "FCFマージン",
  cfo_net_income: "営業CF / 純利益",
  equity_ratio: "自己資本比率",
  cash_to_assets: "現金 / 総資産",
  eps_cagr: "EPS成長率",
  sales_cagr: "売上成長率",
  operating_income_cagr: "営業利益成長率",
  cfo_cagr: "営業CF成長率",
  pe_own_percentile: "PER自社履歴",
  pb_own_percentile: "PBR自社履歴",
  dividend_yield_own_percentile: "配当利回り自社履歴",
  fcf_yield_own_percentile: "FCF利回り自社履歴",
  fair_value_margin_of_safety: "理論価値からの割安率",
  drawdown_52_week: "52週高値からの下落率",
  ma_200_deviation: "200日線乖離",
  ma_50_deviation: "50日線乖離",
  rsi_14: "RSI(14)",
};

const query = (selector, root = document) => root.querySelector(selector);
const queryAll = (selector, root = document) => [...root.querySelectorAll(selector)];

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function formatMoney(value, currency) {
  if (value === null || value === undefined || !Number.isFinite(Number(value))) {
    return "—";
  }
  return new Intl.NumberFormat("ja-JP", {
    style: "currency",
    currency,
    maximumFractionDigits: currency === "JPY" ? 0 : 2,
  }).format(value);
}

function formatPercent(value) {
  if (value === null || value === undefined) return "—";
  return new Intl.NumberFormat("ja-JP", {
    style: "percent",
    maximumFractionDigits: 2,
  }).format(value);
}

function formatNumber(value, maximumFractionDigits = 2) {
  if (value === null || value === undefined || !Number.isFinite(Number(value))) {
    return "—";
  }
  return new Intl.NumberFormat("ja-JP", { maximumFractionDigits }).format(value);
}

function sourceProvider(source) {
  if (typeof source === "string") return source;
  return source?.provider || "未取得";
}

function riskLabel(level) {
  return {
    critical: "重大",
    high: "高",
    medium: "中",
    low: "低",
    none_detected: "検出なし",
  }[level] ?? "不明";
}

function formatDate(value) {
  if (!value) return "未記録";
  const date = new Date(value);
  return Number.isNaN(date.getTime())
    ? String(value)
    : new Intl.DateTimeFormat("ja-JP", { dateStyle: "medium" }).format(date);
}

function announce(message, type = "success") {
  const toast = query("#toast");
  toast.textContent = message;
  toast.classList.toggle("error", type === "error");
  toast.classList.add("visible");
  clearTimeout(announce.timeout);
  announce.timeout = setTimeout(() => toast.classList.remove("visible"), 3200);
}

function activeHoldings() {
  const holdings = state.vaultSession?.vault.holdings ?? [];
  if (state.dataset?.source !== "private-real") return holdings;
  const companies = new Map(
    state.dataset.companies.map((company) => [company.ticker, company]),
  );
  return holdings.map((holding) => {
    const dividend = companies.get(holding.ticker)?.market?.annual_dividend_per_share;
    return {
      ...holding,
      annual_dividend_per_share: Number.isFinite(dividend) ? dividend : null,
    };
  });
}

function setView(viewName, updateHash = true) {
  const view = VIEW_NAMES[viewName] ? viewName : "ranking";
  state.currentView = view;
  queryAll("[data-view]").forEach((section) => {
    section.hidden = section.dataset.view !== view;
  });
  queryAll("[data-view-target]").forEach((button) => {
    if (button.dataset.viewTarget === view) {
      button.setAttribute("aria-current", "page");
    } else {
      button.removeAttribute("aria-current");
    }
  });
  query("#current-view-name").textContent = VIEW_NAMES[view];
  document.title = `${VIEW_NAMES[view]} · DividendOS`;
  document.body.classList.remove("menu-open");
  query("#mobile-menu").setAttribute("aria-expanded", "false");
  if (updateHash) history.replaceState(null, "", `#${view}`);
  query("#main-content").focus({ preventScroll: true });
}

function kpiCard(label, value, note, primary = false) {
  const card = element("article", `kpi-card${primary ? " primary" : ""}`);
  card.append(element("p", "", label), element("strong", "", value), element("small", "", note));
  return card;
}

function renderDashboard() {
  const privateMode = Boolean(state.vaultSession);
  const vaultExists = state.repository.exists();
  const metrics = calculatePortfolio(activeHoldings());
  const primaryCurrency = metrics.currencies.find((item) => item.currency === "JPY")
    ?? metrics.currencies[0]
    ?? null;
  const banner = query("#mode-banner");
  banner.className = "demo-banner private";
  banner.replaceChildren(
    element(
      "strong",
      "",
      state.dataset.source === "private-real"
        ? "PRIVATE REAL DATA"
        : "REAL DATA NOT LOADED",
    ),
    element(
      "span",
      "",
      state.dataset.source === "private-real"
        ? `実データ ${state.dataset.evaluated_count}社を読込済み。未取得値は空欄のまま表示します。`
        : "公開版にはライセンス対象の実データを含めません。ローカル更新後に利用してください。",
    ),
  );
  query("#as-of").textContent = state.dataset.as_of
    ? formatDate(state.dataset.as_of)
    : "未取得";
  query("#source-label").textContent = state.dataset.source;

  const kpis = query("#dashboard-kpis");
  kpis.replaceChildren();
  kpis.append(
    kpiCard(
      state.config.portfolio.primary_kpi_label,
      primaryCurrency
        ? formatMoney(primaryCurrency.annual_dividend_income, primaryCurrency.currency)
        : "—",
      primaryCurrency
        ? `${primaryCurrency.currency}・${primaryCurrency.position_count}銘柄`
        : "保有銘柄を追加してください",
      true,
    ),
    kpiCard(
      "投資元本",
      primaryCurrency
        ? formatMoney(primaryCurrency.invested_capital, primaryCurrency.currency)
        : "—",
      "平均取得単価 × 保有数量",
    ),
    kpiCard(
      "取得利回り",
      primaryCurrency ? formatPercent(primaryCurrency.yield_on_cost) : "—",
      "年間配当 ÷ 投資元本",
    ),
    kpiCard(
      "配当データ網羅性",
      privateMode ? "解除中" : vaultExists ? "ロック中" : "未作成",
      privateMode
        ? `${metrics.holding_count}銘柄・未取得値は合計に含めません`
        : "架空値で代替しません",
    ),
  );
  renderIncomeBars(metrics);
  renderBoundaryStatus();
  renderNextActions(privateMode, vaultExists, metrics);
}

function renderIncomeBars(metrics) {
  const container = query("#income-bars");
  container.replaceChildren();
  if (!metrics.currencies.length) {
    const empty = element("div", "empty-state");
    empty.append(
      element("div", "empty-icon", "＋"),
      element(
        "h3",
        "",
        state.vaultSession
          ? "配当データがまだありません"
          : state.repository.exists() ? "保管庫を開いてください" : "実運用の準備を始める",
      ),
      element(
        "p",
        "",
        state.vaultSession
          ? "保有銘柄を追加すると、通貨別の年間配当収入を計算します。"
          : "暗号化した実際の保有情報だけからKPIを計算します。",
      ),
    );
    if (!state.vaultSession) {
      const button = element(
        "button",
        "primary-button",
        state.repository.exists() ? "保管庫を開く" : "保管庫を作成",
      );
      button.type = "button";
      button.addEventListener("click", openVaultDialog);
      empty.append(button);
    }
    container.append(empty);
    return;
  }
  const maximum = Math.max(...metrics.currencies.map((item) => item.annual_dividend_income), 1);
  for (const item of metrics.currencies) {
    const row = element("div", "income-row");
    const track = element("div", "income-track");
    const bar = element("i");
    bar.style.width = `${Math.max((item.annual_dividend_income / maximum) * 100, 2)}%`;
    track.append(bar);
    row.append(
      element("span", "", item.currency),
      track,
      element("strong", "", formatMoney(item.annual_dividend_income, item.currency)),
    );
    container.append(row);
  }
}

function renderBoundaryStatus() {
  const container = query("#boundary-status");
  container.replaceChildren();
  const items = [
    ["Company Quality", "v1・600点"],
    ["Buying Opportunity", "v1・400点"],
    ["Risk Engine", "スコア非変更"],
    ["Hard Exclusion", "スコアより優先"],
  ];
  for (const [label, value] of items) {
    const row = element("div", "boundary-item");
    row.append(
      element("span", "", label),
      element("strong", "", value),
    );
    container.append(row);
  }
}

function renderNextActions(privateMode, vaultExists, metrics) {
  const container = query("#next-actions");
  container.replaceChildren();
  const actions = privateMode
    ? [
      metrics.holding_count ? "配当入力値の更新日を確認" : "最初の保有銘柄を登録",
      "暗号化バックアップを保存",
      "未取得データと更新日時を確認",
    ]
    : vaultExists
      ? [
        "暗号化保管庫を開く",
        "保有情報と年間配当収入を確認",
        "作業後に暗号化バックアップを保存",
      ]
      : [
        "暗号化保管庫を作成",
        "実際の保有銘柄を入力またはCSV取込",
        "最初の暗号化バックアップを保存",
      ];
  actions.forEach((text, index) => {
    const item = element("div", "action-item");
    item.append(element("i", "", String(index + 1)), element("span", "", text));
    container.append(item);
  });
}

function acknowledgedAlerts() {
  try {
    const value = JSON.parse(localStorage.getItem(ALERT_ACKNOWLEDGEMENT_KEY) || "[]");
    return new Set(Array.isArray(value) ? value.map(String) : []);
  } catch {
    return new Set();
  }
}

function acknowledgeAlert(alertId) {
  const acknowledged = acknowledgedAlerts();
  acknowledged.add(String(alertId));
  localStorage.setItem(
    ALERT_ACKNOWLEDGEMENT_KEY,
    JSON.stringify([...acknowledged].sort()),
  );
  renderRankingAlerts();
}

function renderRankingAlerts() {
  const container = query("#ranking-alerts");
  const acknowledged = acknowledgedAlerts();
  const alerts = (state.dataset.alerts ?? [])
    .filter((alert) => alert.active !== false)
    .filter((alert) => !acknowledged.has(String(alert.alert_id)));
  container.replaceChildren();
  if (!alerts.length) {
    const calm = element("div", "alert-empty");
    calm.append(
      element("strong", "", "新着アラートなし"),
      element(
        "span",
        "",
        state.dataset.source === "private-real"
          ? "条件を満たす買い時・重大Riskは現在ありません。"
          : "ローカル実データ更新後に判定します。",
      ),
    );
    container.append(calm);
    return;
  }
  alerts.slice(0, 4).forEach((alert) => {
    const item = element(
      "article",
      `alert-item alert-${alert.severity === "risk" ? "risk" : "opportunity"}`,
    );
    const copy = element("div");
    copy.append(
      element("span", "ticker-label", `${alert.ticker} · ${alert.company_name}`),
      element("strong", "", alert.title),
      element("p", "", alert.message),
    );
    const actions = element("div", "alert-actions");
    const company = state.dataset.companies.find(
      (candidate) => candidate.ticker === alert.ticker,
    );
    if (company) {
      const detail = element("button", "secondary-button", "根拠");
      detail.type = "button";
      detail.addEventListener("click", () => showCompany(company));
      actions.append(detail);
    }
    const dismiss = element("button", "icon-button", "×");
    dismiss.type = "button";
    dismiss.setAttribute("aria-label", "この通知を確認済みにする");
    dismiss.addEventListener("click", () => acknowledgeAlert(alert.alert_id));
    actions.append(dismiss);
    item.append(copy, actions);
    container.append(item);
  });
}

function rankingFilters() {
  const minimumYieldInput = Number(query("#ranking-min-yield").value);
  return {
    search: query("#ranking-search").value,
    sortBy: query("#ranking-dimension").value,
    sector: query("#ranking-sector").value,
    risk: query("#ranking-risk").value,
    state: query("#ranking-state").value,
    minimumYield: Number.isFinite(minimumYieldInput) && minimumYieldInput > 0
      ? minimumYieldInput / 100
      : null,
  };
}

function rankMovement(company) {
  if (company.eligible !== true) {
    return "要確認";
  }
  if (!Number.isFinite(company.rank_change) || company.rank_change === 0) {
    return "→";
  }
  return company.rank_change > 0
    ? `↑${company.rank_change}`
    : `↓${Math.abs(company.rank_change)}`;
}

function displayPosition(company, position) {
  if (company.eligible === true && Number.isFinite(company.rank)) {
    return String(company.rank).padStart(2, "0");
  }
  return `R${String(position + 1).padStart(2, "0")}`;
}

function investmentStateLabel(company) {
  const labels = {
    investment_candidate: "投資候補",
    conditional_candidate: "条件付き候補",
    evidence_required: "要確認",
    investment_hold: "投資保留",
    not_calculable: "算定不能",
    hard_excluded: "Hard Exclusion",
  };
  return labels[company?.investment_state] || "状態未取得";
}

function confidenceText(company) {
  const value = Number.isFinite(company?.data_confidence)
    ? formatPercent(company.data_confidence)
    : "未取得";
  return `${company?.data_confidence_label || "未判定"} ${value}`;
}

function rankingCard(company, position) {
  const card = element("article", "decision-card");
  card.tabIndex = 0;
  const head = element("div", "decision-card-head");
  const rank = element("div", "decision-rank");
  rank.append(
    element("strong", "", displayPosition(company, position)),
    element("small", company.rank_change > 0 ? "up" : company.rank_change < 0 ? "down" : "", rankMovement(company)),
  );
  const identity = element("div", "decision-identity");
  identity.append(
    element("span", "ticker-label", `${company.ticker} · ${company.sector ?? "業種未取得"}`),
    element("h2", "", company.name),
  );
  const index = element("div", "priority-score");
  index.append(
    element("strong", "", formatNumber(priorityFor(company), 1)),
    element("small", "", company.decision_label || "—"),
  );
  head.append(rank, identity, index);

  const facts = element("div", "decision-facts");
  [
    ["現在株価", formatMoney(company.market.price, company.currency)],
    ["予想利回り", formatPercent(company.market.dividend_yield)],
    ["連続増配", Number.isFinite(company.dividend_history?.consecutive_growth_years)
      ? `${company.dividend_history.consecutive_growth_years}年`
      : "—"],
    ["割安率", formatPercent(company.valuation?.margin_of_safety)],
    ["買い目安", formatMoney(company.valuation?.buy_reference, company.currency)],
    ["Risk", riskLabel(company.risk_engine.level)],
  ].forEach(([label, value]) => {
    const item = element("div");
    item.append(element("span", "", label), element("strong", "", value));
    facts.append(item);
  });
  const scoreLine = element("div", "decision-score-line");
  scoreLine.append(
    element("span", "", `企業品質 ${formatNumber(company.company_quality.total)} / 600`),
    element("span", "", `買い場 ${formatNumber(company.buying_opportunity.total)} / 400`),
    element("span", "", `更新 ${formatDate(company.market.price_date)}`),
  );
  card.append(head, facts, scoreLine);
  card.addEventListener("click", () => showCompany(company));
  card.addEventListener("keydown", (event) => {
    if (event.key === "Enter") showCompany(company);
  });
  return card;
}

function renderRanking() {
  query("#ranking-as-of").textContent = state.dataset.as_of
    ? formatDate(state.dataset.as_of)
    : "未取得";
  query("#ranking-source").textContent = state.dataset.source === "private-real"
    ? `${state.dataset.evaluated_count ?? 0}社をルール評価`
    : "ローカル実データ未読込";
  renderRankingAlerts();

  const ranked = productionRanking(state.dataset.companies, rankingFilters());
  const newestPrice = ranked
    .filter((company) => company?.market?.price_date)
    .sort((left, right) => String(right.market.price_date).localeCompare(String(left.market.price_date)))[0];
  query("#ranking-price-basis").textContent = newestPrice
    ? `株価基準 ${formatDate(newestPrice.market.price_date)}（${newestPrice.data_freshness?.price_lag_days ?? "—"}日遅延）`
    : "株価基準日 未取得";
  const body = query("#ranking-body");
  const cards = query("#ranking-cards");
  const summary = query("#ranking-summary");
  body.replaceChildren();
  cards.replaceChildren();
  summary.replaceChildren(
    element("strong", "", `ランキング ${ranked.length}社`),
    element(
      "span",
      "",
      `評価 ${state.dataset.evaluated_count ?? 0}社 / ランキング対象 ${state.dataset.eligible_count ?? 0}社`,
    ),
  );
  if (!ranked.length) {
    const reasonEntries = Object.entries(state.dataset.ineligible_reason_counts ?? {})
      .sort((left, right) => right[1] - left[1])
      .slice(0, 3);
    const reasonText = reasonEntries.length
      ? reasonEntries.map(([reason, count]) => `${count}社: ${reason}`).join(" / ")
      : state.dataset.ranking_status;
    const message = state.dataset.source === "private-real"
      ? `現在の取得範囲では投資優先指数を算定できる銘柄がありません。${reasonText || ""}`
      : "公開版には実データを含めません。Windows版でデータ更新を実行してください。";
    const row = document.createElement("tr");
    const cell = element("td", "empty-state", message);
    cell.colSpan = 8;
    row.append(cell);
    body.append(row);
    cards.append(element("p", "empty-state", message));
    return;
  }
  ranked.forEach((company, index) => {
    const row = document.createElement("tr");
    const identity = element("td", "ranking-identity");
    identity.append(
      element("span", "ticker-label", `${company.ticker} · ${company.sector ?? "—"}`),
      element("strong", "", company.name),
      element("small", "", company.decision_label || "—"),
    );
    const priority = element("td", "priority-cell");
    priority.append(
      element("strong", "", formatNumber(priorityFor(company), 1)),
      element("small", "", `/ 100 · ${investmentStateLabel(company)}`),
    );
    const market = element("td");
    market.append(
      element("strong", "", formatMoney(company.market.price, company.currency)),
      element("small", "", `利回り ${formatPercent(company.market.dividend_yield)}`),
    );
    const dividend = element("td");
    dividend.append(
      element("strong", "", Number.isFinite(company.dividend_history?.consecutive_growth_years)
        ? `${company.dividend_history.consecutive_growth_years}年増配`
        : "増配履歴未取得"),
      element("small", "", Number.isFinite(company.dividend_history?.consecutive_non_decrease_years)
        ? `非減配 ${company.dividend_history.consecutive_non_decrease_years}年`
        : "非減配 —"),
    );
    const value = element("td");
    value.append(
      element("strong", "", `割安 ${formatPercent(company.valuation?.margin_of_safety)}`),
      element("small", "", `買い目安 ${formatMoney(company.valuation?.buy_reference, company.currency)}`),
    );
    const scores = element("td");
    scores.append(
      element("strong", "", `${formatNumber(company.company_quality.total)} / 600`),
      element("small", "", `${formatNumber(company.buying_opportunity.total)} / 400`),
    );
    const risk = element("td");
    risk.append(
      element("span", `risk-tag risk-${company.risk_engine.level}`, riskLabel(company.risk_engine.level)),
      element("small", "", `信頼度 ${confidenceText(company)}`),
      element("small", "", `株価 ${formatDate(company.market.price_date)}`),
    );
    const position = element("td", "rank-number");
    position.append(
      element("strong", "", displayPosition(company, index)),
      element("small", company.rank_change > 0 ? "up" : company.rank_change < 0 ? "down" : "", rankMovement(company)),
    );
    row.append(position, identity, priority, market, dividend, value, scores, risk);
    row.addEventListener("click", () => showCompany(company));
    row.tabIndex = 0;
    row.addEventListener("keydown", (event) => {
      if (event.key === "Enter") showCompany(company);
    });
    body.append(row);
    cards.append(rankingCard(company, index));
  });
}

function companyCard(company) {
  const card = element("article", "company-card");
  card.dataset.search = `${company.ticker} ${company.name}`.toLowerCase();
  const head = element("div", "company-card-head");
  const identity = element("div");
  identity.append(
    element("p", "ticker-label", company.ticker),
    element("h2", "", company.name),
  );
  head.append(
    identity,
    element(
      "span",
      `eligibility-tag ${isHardExcluded(company) ? "excluded" : "eligible"}`,
      company.eligible ? "eligible" : isHardExcluded(company) ? "excluded" : "算定不能",
    ),
  );
  const scores = element("div", "score-grid");
  scores.append(
    scoreBox("Company Quality", company.company_quality.total, state.scoring.company_quality.maximum),
    scoreBox("Buying Opportunity", company.buying_opportunity.total, state.scoring.buying_opportunity.maximum),
  );
  const meta = element("div", "company-meta");
  const metadata = [
    ["配当利回り", formatPercent(company.market.dividend_yield)],
    ["1株年間配当", formatMoney(company.market.annual_dividend_per_share, company.currency)],
    ["Risk", company.risk_engine.level.toUpperCase()],
  ];
  metadata.forEach(([label, value]) => {
    const item = element("div");
    item.append(element("span", "", label), element("strong", "", value));
    meta.append(item);
  });
  const actions = element("div", "card-actions");
  const button = element("button", "secondary-button", "根拠を見る");
  button.type = "button";
  button.addEventListener("click", () => showCompany(company));
  actions.append(button);
  card.append(head, scores, meta, actions);
  return card;
}

function scoreBox(label, value, maximum) {
  const box = element("div", "score-box");
  box.append(
    element("span", "", label),
    element("strong", "", value === null ? "算定不能" : String(value)),
    element("small", "", ` / ${maximum}`),
  );
  return box;
}

function renderCompanies() {
  const grid = query("#company-grid");
  const search = query("#company-search").value.trim().toLowerCase();
  const matches = state.dataset.companies.filter((company) => (
    !search
    || `${company.ticker} ${company.name}`.toLowerCase().includes(search)
  ));
  const visible = matches.slice(0, 100);
  grid.replaceChildren(...visible.map(companyCard));
  if (matches.length > visible.length) {
    const note = element(
      "p",
      "input-note",
      `${matches.length}社中100社を表示しています。銘柄コードまたは企業名で絞り込んでください。`,
    );
    note.classList.add("company-result-note");
    grid.prepend(note);
  } else if (!matches.length) {
    grid.append(
      element(
        "p",
        "empty-state",
        "一致する実在企業は現在の取得データにありません。",
      ),
    );
  }
}

function filterCompanies() {
  renderCompanies();
}

function metricRawValue(metric) {
  if (!Number.isFinite(metric?.raw_value)) return "未取得";
  if (
    /cagr|ratio|yield|margin|deviation|drawdown|safety/.test(metric.metric_id)
  ) {
    return formatPercent(metric.raw_value);
  }
  return formatNumber(metric.raw_value, 3);
}

function scoreEvidenceSection(title, score, facets) {
  const section = element("section", "detail-section score-evidence");
  section.append(
    element("p", "eyebrow", "RULE-BASED SCORE"),
    element(
      "h3",
      "",
      `${title} ${score.total === null ? "算定不能" : formatNumber(score.total)} / ${score.maximum}`,
    ),
  );
  if (score.reason) section.append(element("p", "warning-copy", score.reason));
  const facetGrid = element("div", "facet-grid");
  (facets ?? []).forEach((facet) => {
    const item = element("div", "facet-card");
    item.append(
      element("span", "", facet.label),
      element(
        "strong",
        "",
        facet.points === null
          ? "算定不能"
          : `${formatNumber(facet.points)} / ${formatNumber(facet.maximum)}`,
      ),
      element(
        "small",
        "",
        facet.status === "provisional"
          ? `暫定・取得率 ${formatPercent(facet.coverage)}`
          : "計算済み",
      ),
    );
    facetGrid.append(item);
  });
  section.append(facetGrid);
  if (score.metrics?.length) {
    const wrapper = element("div", "table-wrap");
    const table = element("table", "data-table evidence-table");
    const head = document.createElement("thead");
    const header = document.createElement("tr");
    ["評価項目", "入力値", "点数", "状態・理由"].forEach((label) => {
      header.append(element("th", "", label));
    });
    head.append(header);
    const body = document.createElement("tbody");
    score.metrics.forEach((metric) => {
      const row = document.createElement("tr");
      row.append(
        element("td", "", METRIC_LABELS[metric.metric_id] ?? metric.metric_id),
        element("td", "", metricRawValue(metric)),
        element(
          "td",
          "",
          metric.points === null
            ? "—"
            : `${formatNumber(metric.points)} / ${formatNumber(metric.maximum)}`,
        ),
        element("td", "", metric.reason || (metric.status === "calculated" ? "計算済み" : metric.status)),
      );
      body.append(row);
    });
    table.append(head, body);
    wrapper.append(table);
    section.append(wrapper);
  }
  return section;
}

function valuationSection(company) {
  const valuation = company.valuation ?? {};
  const section = element("section", "detail-section");
  section.append(
    element("p", "eyebrow", "OWN-HISTORY FAIR VALUE"),
    element("h3", "", "理論価格レンジと買い目安"),
  );
  const grid = element("div", "valuation-grid");
  [
    ["保守的価格", valuation.conservative],
    ["標準価格", valuation.standard],
    ["強気価格", valuation.optimistic],
    ["買い目安", valuation.buy_reference],
    ["強い買い目安", valuation.strong_buy_reference],
    ["現在の割安率", valuation.margin_of_safety, "percent"],
  ].forEach(([label, value, type]) => {
    const item = element("div");
    item.append(
      element("span", "", label),
      element(
        "strong",
        "",
        type === "percent"
          ? formatPercent(value)
          : formatMoney(value, valuation.currency || company.currency),
      ),
    );
    grid.append(item);
  });
  section.append(grid);
  if (valuation.reason) section.append(element("p", "warning-copy", valuation.reason));
  if (valuation.methods?.length) {
    const list = element("div", "method-list");
    valuation.methods.forEach((method) => {
      const item = element("div", "method-row");
      item.append(
        element("span", "", method.method_id),
        element("strong", "", formatMoney(method.value, company.currency)),
        element("small", "", `${method.evidence_label}: ${formatNumber(method.evidence_value, 3)}`),
      );
      list.append(item);
    });
    section.append(list);
  }
  section.append(
    element(
      "p",
      "input-note",
      "自社過去のPER・PBR・配当利回り・FCF利回りから算出した検討用レンジです。株価予想や利益保証ではありません。",
    ),
  );
  return section;
}

function dividendHistorySection(company) {
  const dividend = company.dividend_history ?? {};
  const section = element("section", "detail-section");
  section.append(
    element("p", "eyebrow", "DIVIDEND HISTORY"),
    element("h3", "", "増配・減配履歴"),
  );
  const stats = element("div", "valuation-grid");
  [
    ["連続増配", Number.isFinite(dividend.consecutive_growth_years) ? `${dividend.consecutive_growth_years}年` : "未取得"],
    ["連続非減配", Number.isFinite(dividend.consecutive_non_decrease_years) ? `${dividend.consecutive_non_decrease_years}年` : "未取得"],
    ["減配回数", Number.isFinite(dividend.cut_count) ? `${dividend.cut_count}回` : "未取得"],
    ["特別配当区分", dividend.special_dividend_classification === "unavailable" ? "未分類" : dividend.special_dividend_classification],
  ].forEach(([label, value]) => {
    const item = element("div");
    item.append(element("span", "", label), element("strong", "", value));
    stats.append(item);
  });
  section.append(stats);
  if (dividend.history?.length) {
    const list = element("div", "history-list");
    dividend.history.slice(-10).reverse().forEach((record) => {
      const item = element("div", "method-row");
      item.append(
        element("span", "", formatDate(record.period_end)),
        element("strong", "", formatMoney(record.dividend_per_share, company.currency)),
        element("small", "", record.source),
      );
      list.append(item);
    });
    section.append(list);
  } else {
    section.append(element("p", "warning-copy", "配当履歴は未取得です。0円としては扱いません。"));
  }
  return section;
}

function showCompany(company) {
  const target = query("#company-detail");
  target.replaceChildren();
  const hero = element("div", "detail-hero");
  const identity = element("div");
  identity.append(
    element("p", "eyebrow", `${company.ticker} · ${company.sector ?? "業種未取得"}`),
    element("h2", "", company.name),
    element("p", "", company.eligibility_reason),
  );
  const priority = element("div", "priority-score priority-score-large");
  priority.append(
    element("span", "", "投資優先指数"),
    element("strong", "", formatNumber(company.priority_index, 1)),
    element("small", "", company.decision_label || "算定不能"),
  );
  hero.append(identity, priority);

  const overview = element("section", "detail-section");
  overview.append(
    element("p", "eyebrow", "DECISION SNAPSHOT"),
    element("h3", "", "数十秒で確認する投資判断"),
  );
  const overviewGrid = element("div", "valuation-grid");
  [
    ["現在株価", formatMoney(company.market.price, company.currency)],
    ["予想配当利回り", formatPercent(company.market.dividend_yield)],
    ["配当性向", formatPercent(company.market.payout_ratio)],
    ["FCF配当性向", formatPercent(company.market.fcf_payout_ratio)],
    ["割安率", formatPercent(company.valuation?.margin_of_safety)],
    ["データ信頼度", confidenceText(company)],
    ["株価の遅延", Number.isFinite(company.data_freshness?.price_lag_days)
      ? `${company.data_freshness.price_lag_days}日`
      : "未取得"],
  ].forEach(([label, value]) => {
    const item = element("div");
    item.append(element("span", "", label), element("strong", "", value));
    overviewGrid.append(item);
  });
  overview.append(overviewGrid);

  const scores = element("div", "detail-scores");
  scores.append(
    detailScore("企業品質", company.company_quality.total, state.scoring.company_quality.maximum, company.company_quality.status),
    detailScore("買い場", company.buying_opportunity.total, state.scoring.buying_opportunity.maximum, company.buying_opportunity.status),
  );
  const riskSection = element("section", "detail-section");
  riskSection.append(
    element("p", "eyebrow", "INDEPENDENT RISK ENGINE"),
    element("h3", "", `Risk: ${riskLabel(company.risk_engine.level)}`),
  );
  if (company.risk_engine.warnings?.length) {
    const list = element("div", "risk-list");
    company.risk_engine.warnings.forEach((warning) => {
      const item = element("article", `risk-warning risk-${warning.level}`);
      item.append(
        element("strong", "", METRIC_LABELS[warning.rule_id] ?? warning.rule_id),
        element("p", "", warning.message),
        element("small", "", `${warning.level} · ${formatDate(warning.observed_at)}`),
      );
      list.append(item);
    });
    riskSection.append(list);
  } else {
    riskSection.append(
      element(
        "p",
        "",
        "現在の取得範囲では定量警告は検出されていません。リスクが存在しないことの証明ではありません。",
      ),
    );
  }
  const exclusionSection = element("section", "detail-section");
  exclusionSection.append(
    element("p", "eyebrow", "HARD EXCLUSION FIRST"),
    element("h3", "", `ランキング状態: ${investmentStateLabel(company)}`),
  );
  const exclusionList = element("div", "method-list");
  (company.hard_exclusions ?? []).forEach((rule) => {
    const item = element("div", "method-row");
    item.append(
      element("span", "", rule.rule),
      element(
        "strong",
        `status-${rule.status}`,
        rule.status === "triggered"
          ? "該当"
          : rule.status === "not_triggered"
            ? "非該当"
            : "未確認",
      ),
      element("small", "", rule.reason),
    );
    exclusionList.append(item);
  });
  exclusionSection.append(exclusionList);

  const sources = element("section", "detail-section");
  sources.append(
    element("p", "eyebrow", "SOURCE & FRESHNESS"),
    element("h3", "", "取得元と更新日時"),
  );
  const sourceGrid = element("div", "valuation-grid");
  [
    ["企業情報", sourceProvider(company.sources?.company), company.data_freshness?.company_as_of],
    ["株価", sourceProvider(company.sources?.price), company.data_freshness?.latest_price_date],
    ["財務", sourceProvider(company.sources?.financial), company.data_freshness?.latest_financial_disclosed_at],
    ["評価式", state.dataset.rule_version, state.dataset.as_of],
  ].forEach(([label, provider, updated]) => {
    const item = element("div");
    item.append(
      element("span", "", label),
      element("strong", "", provider),
      element("small", "", formatDate(updated)),
    );
    sourceGrid.append(item);
  });
  sources.append(sourceGrid);

  target.append(
    hero,
    overview,
    scores,
    valuationSection(company),
    dividendHistorySection(company),
    scoreEvidenceSection(
      "企業品質",
      company.company_quality,
      company.facets?.company_quality,
    ),
    scoreEvidenceSection(
      "買い場",
      company.buying_opportunity,
      company.facets?.buying_opportunity,
    ),
    riskSection,
    exclusionSection,
    sources,
  );
  query("#company-dialog").showModal();
}

function detailScore(label, value, maximum, status) {
  const item = element("div", "detail-score");
  item.append(
    element("span", "", label),
    element("strong", "", value === null ? `算定不能 / ${maximum}` : `${value} / ${maximum}`),
    element("small", "", status === "provisional" ? "一部未取得・暫定正規化" : ""),
  );
  return item;
}

function lockedContent(kind) {
  const panel = element("section", "locked-panel");
  const content = element("div");
  content.append(
    element("div", "lock-mark", "⌁"),
    element("p", "eyebrow", "ENCRYPTED LOCAL VAULT"),
    element("h2", "", `${kind}はロックされています`),
    element("p", "", "実データは公開デモと分離されています。パスフレーズは保存・送信されず、保管庫の復旧にも使用できません。"),
  );
  const button = element("button", "primary-button", state.repository.exists() ? "保管庫を開く" : "保管庫を作成");
  button.type = "button";
  button.addEventListener("click", openVaultDialog);
  content.append(button);
  panel.append(content);
  return panel;
}

function renderPortfolio() {
  const target = query("#portfolio-content");
  target.replaceChildren();
  query("#add-holding").hidden = !state.vaultSession;
  if (!state.vaultSession) {
    target.append(lockedContent("ポートフォリオ"));
    return;
  }
  const holdings = state.vaultSession.vault.holdings;
  const metrics = calculatePortfolio(holdings);
  const summary = element("div", "portfolio-summary");
  if (metrics.currencies.length) {
    for (const item of metrics.currencies) {
      const card = element("article", "summary-card");
      card.append(
        element("span", "", `${item.currency} 年間配当収入`),
        element("strong", "", formatMoney(item.annual_dividend_income, item.currency)),
        element("small", "", `取得利回り ${formatPercent(item.yield_on_cost)} · ${item.position_count}銘柄`),
      );
      summary.append(card);
    }
  } else {
    const card = element("article", "summary-card");
    card.append(element("span", "", "年間配当収入"), element("strong", "", "—"), element("small", "", "保有銘柄を追加してください"));
    summary.append(card);
  }
  target.append(summary);
  if (!holdings.length) {
    const empty = element("section", "panel empty-state");
    empty.append(element("div", "empty-icon", "＋"), element("h3", "", "最初の保有銘柄を追加"), element("p", "", "税引前の1株年間配当を入力すると、年間配当収入と取得利回りを計算します。"));
    target.append(empty);
    return;
  }
  const panel = element("section", "panel");
  const wrap = element("div", "table-wrap");
  const table = element("table", "data-table");
  const thead = document.createElement("thead");
  const header = document.createElement("tr");
  ["銘柄", "通貨", "数量", "平均取得単価", "1株年間配当", "年間配当", "操作"].forEach((label) => header.append(element("th", "", label)));
  thead.append(header);
  const body = document.createElement("tbody");
  holdings.forEach((holding) => {
    const row = document.createElement("tr");
    const identity = element("td");
    identity.append(element("span", "ticker-label", holding.ticker), element("strong", "", holding.name));
    const actions = element("td");
    const edit = element("button", "text-button", "編集");
    edit.type = "button";
    edit.addEventListener("click", () => openHoldingDialog(holding));
    const remove = element("button", "text-button danger", "削除");
    remove.type = "button";
    remove.addEventListener("click", () => deleteHolding(holding));
    actions.append(edit, remove);
    row.append(
      identity,
      element("td", "", holding.currency),
      element("td", "", String(holding.shares)),
      element("td", "", formatMoney(holding.average_cost, holding.currency)),
      element("td", "", formatMoney(holding.annual_dividend_per_share, holding.currency)),
      element("td", "", formatMoney(holding.shares * holding.annual_dividend_per_share, holding.currency)),
      actions,
    );
    body.append(row);
  });
  table.append(thead, body);
  wrap.append(table);
  panel.append(wrap);
  target.append(panel);
}

function renderWatchlist() {
  const target = query("#watchlist-content");
  target.replaceChildren();
  query("#add-watchlist").hidden = !state.vaultSession;
  if (!state.vaultSession) {
    target.append(lockedContent("ウォッチリスト"));
    return;
  }
  const records = state.vaultSession.vault.watchlist;
  if (!records.length) {
    const empty = element("section", "panel empty-state");
    empty.append(element("div", "empty-icon", "＋"), element("h3", "", "確認対象はありません"), element("p", "", "企業名と確認メモだけを保存できます。スコアやRiskは自動生成しません。"));
    target.append(empty);
    return;
  }
  const grid = element("div", "watchlist-grid");
  records.forEach((record) => {
    const card = element("article", "watch-card");
    card.append(
      element("p", "ticker-label", record.ticker),
      element("h2", "", record.name),
      element("p", "", record.note || "確認メモなし"),
    );
    const foot = document.createElement("footer");
    const remove = element("button", "text-button danger", "削除");
    remove.type = "button";
    remove.addEventListener("click", () => deleteWatchlist(record));
    foot.append(element("span", "", formatDate(record.updated_at)), remove);
    card.append(foot);
    grid.append(card);
  });
  target.append(grid);
}

function renderCoverage() {
  const target = query("#coverage-content");
  target.replaceChildren();
  const coverages = state.dataset.companies.map(companyCoverage);
  const available = coverages.reduce((sum, coverage) => sum + coverage.available, 0);
  const total = coverages.reduce((sum, coverage) => sum + coverage.total, 0);
  const ratio = total ? available / total : 0;
  query("#coverage-pill").textContent = `${Math.round(ratio * 100)}%`;
  const grid = element("div", "coverage-grid");
  const publicCard = element("article", "coverage-card");
  publicCard.append(
    element("p", "eyebrow", "DATASET STATUS"),
    element("h2", "", state.dataset.source === "private-real" ? "ローカル実データ" : "実データ未読込"),
    element("p", "", `基準日 ${state.dataset.as_of ?? "未取得"}。取得元 ${state.dataset.source}。`),
  );
  const meter = element("div", "coverage-meter");
  const fill = element("i");
  fill.style.width = `${ratio * 100}%`;
  meter.append(fill);
  publicCard.append(meter, element("p", "", `${available} / ${total} の表示項目を取得済み`));
  const providerCard = element("article", "coverage-card");
  providerCard.append(
    element("p", "eyebrow", "PRIVATE PROVIDER PIPELINE"),
    element("h2", "", "実データ接続"),
    element("p", "", `J-Quants・EDINET・CSV・許可済Webの共通Schema経路。評価式 ${state.dataset.rule_version}。`),
  );
  const providerList = element("ul", "coverage-list");
  [
    ["評価対象企業", `${state.dataset.evaluated_count ?? 0}社`],
    ["適格ランキング", `${state.dataset.eligible_count ?? 0}社`],
    ["警告件数", `${state.dataset.data_quality?.warning_count ?? 0}件`],
    ["ランキング状態", state.dataset.ranking_status],
  ].forEach(([label, value]) => {
    const item = element("li");
    item.append(element("span", "", label), element("strong", "", value));
    providerList.append(item);
  });
  providerCard.append(providerList);
  const privateCard = element("article", "coverage-card");
  privateCard.append(
    element("p", "eyebrow", "PRIVATE WORKSPACE"),
    element("h2", "", "ローカル保有データ"),
    element("p", "", state.vaultSession
      ? `${state.vaultSession.vault.holdings.length}件の保有銘柄、${state.vaultSession.vault.watchlist.length}件の確認対象。`
      : "保管庫はロック中です。内容を読み取っていません。"),
  );
  const blockers = element("article", "coverage-card");
  blockers.append(
    element("p", "eyebrow", "RELEASE BLOCKERS"),
    element("h2", "", "未決事項"),
  );
  const blockerList = element("ul", "coverage-list");
  [
    ["財務・価格の長期履歴", "取得期間不足"],
    ["定性Hard Exclusion証拠", "未収集"],
    ["企業行動・配当履歴", "取得元不足"],
    ["配当・税・為替規約", "一部未決"],
    ["バックテスト契約", "OQ-0008"],
  ].forEach(([label, value]) => {
    const item = element("li");
    item.append(element("span", "", label), element("strong", "", value));
    blockerList.append(item);
  });
  blockers.append(blockerList);
  grid.append(publicCard, providerCard, privateCard, blockers);
  target.append(grid);
}

function renderSettings() {
  const target = query("#settings-content");
  target.replaceChildren();
  const grid = element("div", "settings-grid");
  const vaultCard = element("section", "settings-card");
  vaultCard.append(
    element("p", "eyebrow", "ENCRYPTED VAULT"),
    element("h2", "", state.vaultSession ? "保管庫は開いています" : state.repository.exists() ? "保管庫はロック中です" : "保管庫は未作成です"),
    element("p", "", "AES-256-GCMで認証付き暗号化します。パスフレーズを忘れると復旧できません。"),
  );
  const vaultButtons = element("div", "button-row");
  const mainAction = element("button", "primary-button", state.vaultSession ? "ロック" : state.repository.exists() ? "開く" : "作成");
  mainAction.type = "button";
  mainAction.addEventListener("click", state.vaultSession ? lockVault : openVaultDialog);
  vaultButtons.append(mainAction);
  if (state.repository.exists()) {
    const backup = element("button", "secondary-button", "暗号化バックアップ");
    backup.type = "button";
    backup.addEventListener("click", exportBackup);
    vaultButtons.append(backup);
  }
  const restore = element("button", "secondary-button", "バックアップを復元");
  restore.type = "button";
  restore.addEventListener("click", () => query("#backup-import").click());
  vaultButtons.append(restore);
  if (state.repository.exists()) {
    const remove = element("button", "danger-button", "端末から削除");
    remove.type = "button";
    remove.addEventListener("click", deleteVault);
    vaultButtons.append(remove);
  }
  vaultCard.append(vaultButtons);

  const importCard = element("section", "settings-card");
  importCard.append(
    element("p", "eyebrow", "PORTFOLIO IMPORT"),
    element("h2", "", "保有CSVを取り込む"),
    element("p", "", "canonical列を持つCSVを暗号化保管庫へ追加します。証券会社別取引CSVを価格履歴として推測変換しません。"),
  );
  const importButton = element("button", "secondary-button", "CSVを選択");
  importButton.type = "button";
  importButton.disabled = !state.vaultSession;
  importButton.addEventListener("click", () => query("#holdings-import").click());
  const templateHint = element("p", "", "必須列: ticker, name, currency, shares, average_cost, annual_dividend_per_share");
  importCard.append(element("div", "button-row"));
  query(".button-row", importCard).append(importButton);
  importCard.append(templateHint);

  const appCard = element("section", "settings-card");
  appCard.append(
    element("p", "eyebrow", "BUILD INFORMATION"),
    element("h2", "", `DividendOS ${state.config.app_version}`),
    element("p", "", `Release channel: ${state.config.release_channel}。未取得値は算定不能として扱います。`),
  );
  const appList = element("ul", "coverage-list");
  [
    ["Company Quality上限", `${state.scoring.company_quality.maximum}`],
    ["Buying Opportunity上限", `${state.scoring.buying_opportunity.maximum}`],
    ["運用データ", state.dataset.source],
    ["AIスコア決定", "禁止"],
  ].forEach(([label, value]) => {
    const item = element("li");
    item.append(element("span", "", label), element("strong", "", value));
    appList.append(item);
  });
  appCard.append(appList);

  const operationsCard = element("section", "settings-card");
  operationsCard.append(
    element("p", "eyebrow", "LOCAL OPERATIONS"),
    element("h2", "", "無料データ更新"),
    element("p", "", "`python update_data.py` で公式API・所有者CSV・許可済Webを更新します。実データは data/private/ から公開しません。"),
  );
  grid.append(vaultCard, importCard, appCard, operationsCard);
  target.append(grid);
}

function populateRankingSectors() {
  const select = query("#ranking-sector");
  const current = select.value;
  const sectors = [...new Set(
    state.dataset.companies
      .map((company) => company.sector)
      .filter(Boolean),
  )].sort((left, right) => left.localeCompare(right, "ja"));
  const all = document.createElement("option");
  all.value = "all";
  all.textContent = "すべて";
  const options = sectors.map((sector) => {
    const option = document.createElement("option");
    option.value = sector;
    option.textContent = sector;
    return option;
  });
  select.replaceChildren(all, ...options);
  select.value = sectors.includes(current) ? current : "all";
}

function renderAll() {
  renderDashboard();
  renderRanking();
  renderCompanies();
  renderPortfolio();
  renderWatchlist();
  renderCoverage();
  renderSettings();
  updateModeControls();
}

function updateModeControls() {
  query("#mode-label").textContent = "ローカル運用";
  query("#vault-action-label").textContent = state.vaultSession
    ? "ロックする"
    : state.repository.exists() ? "保管庫を開く" : "保管庫を作る";
  queryAll(".private-only").forEach((button) => {
    button.hidden = !state.vaultSession;
  });
}

function openVaultDialog() {
  if (state.vaultSession) {
    lockVault();
    return;
  }
  const creating = !state.repository.exists();
  const dialog = query("#vault-dialog");
  dialog.dataset.mode = creating ? "create" : "unlock";
  query("#vault-dialog-eyebrow").textContent = creating ? "CREATE PRIVATE VAULT" : "UNLOCK PRIVATE VAULT";
  query("#vault-dialog-title").textContent = creating ? "暗号化保管庫を作成" : "暗号化保管庫を開く";
  query("#vault-dialog-copy").textContent = creating
    ? "12文字以上のパスフレーズを設定してください。復旧手段はありません。"
    : "パスフレーズは保存も送信もされません。";
  query(".create-only").hidden = !creating;
  query("#vault-submit").textContent = creating ? "作成する" : "開く";
  query("#vault-error").textContent = "";
  query("#vault-form").reset();
  dialog.showModal();
  setTimeout(() => query('[name="passphrase"]', dialog).focus(), 0);
}

async function handleVaultSubmit(event) {
  event.preventDefault();
  if (event.submitter?.value === "cancel") {
    query("#vault-dialog").close();
    return;
  }
  const form = event.currentTarget;
  const values = new FormData(form);
  const passphrase = String(values.get("passphrase") ?? "");
  const creating = query("#vault-dialog").dataset.mode === "create";
  const error = query("#vault-error");
  error.textContent = "";
  try {
    if (creating) {
      if (passphrase !== String(values.get("confirmation") ?? "")) {
        throw new Error("確認用パスフレーズが一致しません");
      }
      const session = await createVaultSession(passphrase, state.config);
      const envelope = await sealVault(session, session.vault, state.config);
      state.repository.saveEnvelope(envelope);
      state.vaultSession = { ...session, vault: { ...session.vault, updated_at: envelope.updated_at } };
      announce("暗号化保管庫を作成しました");
    } else {
      state.vaultSession = await unlockVault(
        state.repository.loadEnvelope(),
        passphrase,
        state.config,
      );
      announce("保管庫を開きました");
    }
    form.reset();
    query("#vault-dialog").close();
    renderAll();
  } catch (caught) {
    error.textContent = caught.message;
  }
}

async function saveVault(nextVault, message) {
  const envelope = await sealVault(state.vaultSession, nextVault, state.config);
  state.repository.saveEnvelope(envelope);
  state.vaultSession = {
    ...state.vaultSession,
    vault: { ...nextVault, updated_at: envelope.updated_at },
  };
  renderAll();
  announce(message);
}

function lockVault() {
  state.vaultSession = null;
  renderAll();
  announce("保管庫をロックしました");
}

function openHoldingDialog(holding = null) {
  if (!state.vaultSession) return openVaultDialog();
  const form = query("#holding-form");
  form.reset();
  query("#holding-error").textContent = "";
  query("#holding-title").textContent = holding ? "保有銘柄を編集" : "保有銘柄を追加";
  if (holding) {
    for (const [key, value] of Object.entries(holding)) {
      const field = form.elements.namedItem(key);
      if (field) field.value = value;
    }
  }
  query("#holding-dialog").showModal();
}

async function handleHoldingSubmit(event) {
  event.preventDefault();
  if (event.submitter?.value === "cancel") {
    query("#holding-dialog").close();
    return;
  }
  const form = event.currentTarget;
  const input = Object.fromEntries(new FormData(form).entries());
  const error = query("#holding-error");
  error.textContent = "";
  try {
    const normalized = normalizeHolding(input);
    const holdings = [...state.vaultSession.vault.holdings];
    const index = holdings.findIndex((holding) => holding.id === normalized.id);
    if (index >= 0) holdings[index] = normalized;
    else holdings.push(normalized);
    await saveVault({ ...state.vaultSession.vault, holdings }, "保有銘柄を保存しました");
    query("#holding-dialog").close();
  } catch (caught) {
    error.textContent = caught.message;
  }
}

async function deleteHolding(holding) {
  if (!confirm(`${holding.ticker} ${holding.name} を削除しますか？`)) return;
  const holdings = state.vaultSession.vault.holdings.filter((item) => item.id !== holding.id);
  await saveVault({ ...state.vaultSession.vault, holdings }, "保有銘柄を削除しました");
}

function openWatchlistDialog() {
  if (!state.vaultSession) return openVaultDialog();
  query("#watchlist-form").reset();
  query("#watchlist-error").textContent = "";
  query("#watchlist-dialog").showModal();
}

async function handleWatchlistSubmit(event) {
  event.preventDefault();
  if (event.submitter?.value === "cancel") {
    query("#watchlist-dialog").close();
    return;
  }
  const values = Object.fromEntries(new FormData(event.currentTarget).entries());
  const ticker = String(values.ticker ?? "").trim();
  const name = String(values.name ?? "").trim();
  if (!ticker || !name) {
    query("#watchlist-error").textContent = "銘柄コードと企業名を入力してください";
    return;
  }
  const now = new Date().toISOString();
  const record = {
    id: crypto.randomUUID(),
    ticker,
    name,
    note: String(values.note ?? "").trim(),
    updated_at: now,
  };
  await saveVault(
    { ...state.vaultSession.vault, watchlist: [...state.vaultSession.vault.watchlist, record] },
    "ウォッチリストへ追加しました",
  );
  query("#watchlist-dialog").close();
}

async function deleteWatchlist(record) {
  if (!confirm(`${record.ticker} ${record.name} をウォッチリストから削除しますか？`)) return;
  const watchlist = state.vaultSession.vault.watchlist.filter((item) => item.id !== record.id);
  await saveVault({ ...state.vaultSession.vault, watchlist }, "ウォッチリストから削除しました");
}

function download(name, content, type) {
  const url = URL.createObjectURL(new Blob([content], { type }));
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = name;
  anchor.click();
  setTimeout(() => URL.revokeObjectURL(url), 0);
}

function exportBackup() {
  const envelope = state.repository.loadEnvelope();
  if (!envelope) return;
  const stamp = new Date().toISOString().slice(0, 10);
  download(
    `dividendos-encrypted-backup-${stamp}.json`,
    `${JSON.stringify(envelope, null, 2)}\n`,
    "application/json",
  );
  announce("暗号化バックアップを保存しました");
}

async function importBackup(event) {
  const [file] = event.target.files;
  event.target.value = "";
  if (!file) return;
  try {
    const envelope = JSON.parse(await file.text());
    validateEnvelope(envelope, state.config);
    if (state.repository.exists() && !confirm("現在の保管庫を暗号化バックアップで置き換えますか？")) return;
    state.repository.saveEnvelope(envelope);
    state.vaultSession = null;
    renderAll();
    announce("バックアップを復元しました。パスフレーズで開いて確認してください");
  } catch (caught) {
    announce(caught.message, "error");
  }
}

async function importHoldings(event) {
  const [file] = event.target.files;
  event.target.value = "";
  if (!file || !state.vaultSession) return;
  try {
    const imported = parseHoldingsCsv(await file.text());
    await saveVault(
      {
        ...state.vaultSession.vault,
        holdings: [...state.vaultSession.vault.holdings, ...imported],
      },
      `${imported.length}件の保有銘柄を取り込みました`,
    );
  } catch (caught) {
    announce(caught.message, "error");
  }
}

function deleteVault() {
  if (!confirm("暗号化保管庫をこの端末から削除しますか？バックアップがなければ復旧できません。")) return;
  if (!confirm("本当に削除しますか？この操作は取り消せません。")) return;
  state.repository.delete();
  state.vaultSession = null;
  renderAll();
  announce("暗号化保管庫を端末から削除しました");
}

function updateNetworkState() {
  const container = query("#network-state");
  container.classList.toggle("offline", !navigator.onLine);
  query("span", container).textContent = navigator.onLine ? "オンライン" : "オフライン";
}

function attachEvents() {
  queryAll("[data-view-target]").forEach((button) => {
    button.addEventListener("click", () => setView(button.dataset.viewTarget));
  });
  query(".brand").addEventListener("click", (event) => {
    event.preventDefault();
    setView("ranking");
  });
  query("#mobile-menu").addEventListener("click", () => {
    const open = document.body.classList.toggle("menu-open");
    query("#mobile-menu").setAttribute("aria-expanded", String(open));
  });
  query("#vault-action").addEventListener("click", () => {
    if (state.vaultSession) lockVault();
    else openVaultDialog();
  });
  [
    "#ranking-dimension",
    "#ranking-sector",
    "#ranking-risk",
    "#ranking-state",
  ].forEach((selector) => query(selector).addEventListener("change", renderRanking));
  ["#ranking-search", "#ranking-min-yield"].forEach(
    (selector) => query(selector).addEventListener("input", renderRanking),
  );
  query("#company-search").addEventListener("input", filterCompanies);
  query("#vault-form").addEventListener("submit", handleVaultSubmit);
  query("#holding-form").addEventListener("submit", handleHoldingSubmit);
  query("#watchlist-form").addEventListener("submit", handleWatchlistSubmit);
  query("#add-holding").addEventListener("click", () => openHoldingDialog());
  query("#add-watchlist").addEventListener("click", openWatchlistDialog);
  query("#backup-import").addEventListener("change", importBackup);
  query("#holdings-import").addEventListener("change", importHoldings);
  window.addEventListener("online", updateNetworkState);
  window.addEventListener("offline", updateNetworkState);
  window.addEventListener("hashchange", () => setView(location.hash.slice(1), false));
}

async function registerServiceWorker() {
  if ("serviceWorker" in navigator && (location.protocol === "https:" || location.hostname === "localhost")) {
    try {
      await navigator.serviceWorker.register("./sw.js");
    } catch (error) {
      console.warn("Service worker registration failed", error);
    }
  }
}

async function boot() {
  const loaded = await loadApplicationData();
  state.dataset = loaded.dataset;
  state.scoring = loaded.scoring;
  state.config = loaded.appConfig;
  state.repository = new VaultRepository(
    localStorage,
    state.config.vault.storage_key,
  );
  query("#app-version").textContent = `version ${state.config.app_version}`;
  const currency = query("#holding-currency");
  currency.replaceChildren(...state.config.portfolio.supported_currencies.map((code) => {
    const option = document.createElement("option");
    option.value = code;
    option.textContent = code;
    return option;
  }));
  attachEvents();
  populateRankingSectors();
  renderAll();
  updateNetworkState();
  setView(location.hash.slice(1) || "ranking", false);
  registerServiceWorker();
}

boot().catch((error) => {
  console.error(error);
  const main = query("#main-content");
  main.replaceChildren();
  const failure = element("section", "locked-panel");
  const content = element("div");
  content.append(
    element("div", "lock-mark", "!"),
    element("p", "eyebrow", "STARTUP ERROR"),
    element("h1", "", "アプリを起動できませんでした"),
    element("p", "", `${error.message}。index.htmlを直接開かず、ローカルサーバーまたはGitHub Pagesから開いてください。`),
  );
  failure.append(content);
  main.append(failure);
});
