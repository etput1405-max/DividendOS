import test from "node:test";
import assert from "node:assert/strict";
import { access, readFile } from "node:fs/promises";

async function readJson(relativePath) {
  return JSON.parse(
    await readFile(new URL(`../../${relativePath}`, import.meta.url), "utf8"),
  );
}

test("immutable score maxima remain 600 and 400", async () => {
  const scoring = await readJson("config/scoring.json");
  assert.equal(scoring.company_quality.maximum, 600);
  assert.equal(scoring.buying_opportunity.maximum, 400);
});

test("public artifact contains no synthetic or licensed company data", async () => {
  const [app, dataset] = await Promise.all([
    readJson("config/app.json"),
    readJson("data/application-status.json"),
  ]);
  assert.equal(app.public_data_mode, "public-methodology-only");
  assert.equal(dataset.source, app.public_data_mode);
  assert.deepEqual(dataset.companies, []);
  assert.equal(dataset.ranking_status, "private_data_not_available");
});

test("operational dashboard never substitutes public fixture holdings", async () => {
  const [application, index] = await Promise.all([
    readFile(new URL("../../assets/js/app.js", import.meta.url), "utf8"),
    readFile(new URL("../../index.html", import.meta.url), "utf8"),
  ]);
  assert.match(
    application,
    /state\.vaultSession\?\.vault\.holdings \?\? \[\]/,
  );
  assert.doesNotMatch(application, /publicHoldings/);
  assert.match(application, /架空値で代替しません/);
  assert.match(index, /id="mode-label">ローカル運用</);
  assert.match(index, /高配当・連続増配株の/);
  assert.match(index, /data-view="ranking"/);
  assert.match(application, /location\.hash\.slice\(1\) \|\| "ranking"/);
  assert.doesNotMatch(index, /合成デモ企業詳細|合成デモランキング/);
});

test("vault configuration uses authenticated encryption", async () => {
  const app = await readJson("config/app.json");
  assert.equal(app.vault.cipher.name, "AES-GCM");
  assert.equal(app.vault.cipher.key_length, 256);
  assert.equal(app.vault.key_derivation.hash, "SHA-256");
  assert.equal(app.portfolio.aggregate_across_currencies, false);
});

test("PWA references remain relative and GitHub Pages subpath safe", async () => {
  const [manifest, index, serviceWorker] = await Promise.all([
    readJson("manifest.webmanifest"),
    readFile(new URL("../../index.html", import.meta.url), "utf8"),
    readFile(new URL("../../sw.js", import.meta.url), "utf8"),
  ]);
  assert.equal(manifest.start_url, "./");
  assert.equal(manifest.scope, "./");
  assert.ok(manifest.icons.length > 0);
  for (const icon of manifest.icons) {
    assert.match(icon.src, /^\.\//);
    await access(new URL(`../../${icon.src.slice(2)}`, import.meta.url));
  }
  assert.match(index, /href="\.\/manifest\.webmanifest"/);
  assert.match(index, /src="\.\/assets\/js\/app\.js"/);
  assert.doesNotMatch(index, /(?:href|src)="\//);
  assert.match(serviceWorker, /new URL\(path, self\.registration\.scope\)/);
});

test("every service-worker shell path exists", async () => {
  const serviceWorker = await readFile(
    new URL("../../sw.js", import.meta.url),
    "utf8",
  );
  const shellBlock = serviceWorker.match(
    /const SHELL_PATHS = \[([\s\S]*?)\];/,
  );
  assert.ok(shellBlock, "SHELL_PATHS must remain explicit");
  const paths = [...shellBlock[1].matchAll(/"(\.\/[^"]*)"/g)]
    .map((match) => match[1]);
  assert.ok(paths.length >= 10);
  for (const path of paths) {
    const relative = path === "./" ? "index.html" : path.slice(2);
    await access(new URL(`../../${relative}`, import.meta.url));
  }
});
