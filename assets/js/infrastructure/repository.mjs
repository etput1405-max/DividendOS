export async function fetchJson(path, { optional = false } = {}) {
  const response = await fetch(path, { cache: "no-store" });
  if (optional && response.status === 404) return null;
  if (!response.ok) {
    throw new Error(`${path} の読み込みに失敗しました (${response.status})`);
  }
  return response.json();
}

export async function loadApplicationData() {
  const [privateDataset, fallbackDataset, scoring, appConfig] = await Promise.all([
    fetchJson("./data/private/read-model/app.json", { optional: true }),
    fetchJson("./data/application-status.json"),
    fetchJson("./config/scoring.json"),
    fetchJson("./config/app.json"),
  ]);
  const dataset = privateDataset ?? fallbackDataset;
  const allowedModes = new Set(["private-real", appConfig.public_data_mode]);
  if (!allowedModes.has(dataset?.source)) {
    throw new Error("データの運用モードが許可設定と一致しません");
  }
  return Object.freeze({ dataset, scoring, appConfig });
}
