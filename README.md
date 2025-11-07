# DividendOS

DividendOSは、日本株の長期配当投資を支援するローカルファーストWebアプリです。株価予想や短期売買ではなく、年間配当収入を最重要KPIとして扱います。

- Company Quality: 企業品質のみを600点満点で評価
- Buying Opportunity: 自社の過去バリュエーションとの比較だけを400点満点で評価
- Risk Engine: 警告のみ。スコアを変更しない
- Hard Exclusion: すべてのスコアより先に判定
- AI: 説明のみ。スコアを決定しない

最上位仕様は [AGENTS.md](AGENTS.md) です。投資原則、Design Bible、Architecture、ADRの順に従います。

## 現在の実装状態

実装済み:

- J-Quants API v2、EDINET API、所有者CSV、証券会社CSVマッピング、許可済みWeb構造化データのProvider境界
- Company、PriceHistory、DividendHistory、FinancialStatement、CorporateActionの共通Schema
- 評価式 `dividendos-evaluation-v1.0.0`
- Company Quality 600点、Buying Opportunity 400点の独立計算
- 独立したRisk Engine、スコアより先に判定するHard Exclusion
- 実データの企業検索、正式ランキング生成、欠損・取得元・更新日の表示
- AES-256-GCM暗号化ポートフォリオ、ウォッチリスト、バックアップ、復元
- Windows PowerShell 5.1対応ローカルランチャー
- 日次自動更新スクリプト、更新前バックアップ、監査ログ
- PWA、GitHub Pages用の実データ非同梱ビルド、GitHub Actions

現在の保存済みデータは4,418社ですが、価格履歴は1営業日、財務は108開示に限られます。長期履歴と定性Hard Exclusion証拠が不足しているため、正式ランキングの適格企業は0社です。架空値やサンプル値では補完しません。

## Windowsでの初回設定

1. `Configure-API-Keys.cmd` をダブルクリックし、J-QuantsとEDINETのキーを入力します。
2. 既に開いているPowerShellとDividendOSを閉じ、開き直します。
3. `Update-Data-Now.cmd` を実行し、最初の実データ更新を行います。
4. `Install-Automatic-Update.cmd` を一度実行します。毎日06:30に、Windowsへログオン中の同じユーザーとして更新されます。
5. `Start-DividendOS.cmd` をダブルクリックしてアプリを開きます。

キーの状態だけを確認する場合:

```powershell
.\configure_api_keys.ps1 -Mode Status
```

キーの値はソース、画面、ログ、ZIPへ保存されません。Windowsユーザー環境変数として保存されます。

## 起動と停止

通常は `Start-DividendOS.cmd` をダブルクリックします。ZIPの中から直接実行せず、先に「すべて展開」してください。

PowerShellから起動する場合:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\start_app.ps1
```

任意のカレントディレクトリ、空白を含む配置パスでも、スクリプト自身の場所を基準に起動します。待受先は `127.0.0.1` のみです。終了はランチャー画面で `Ctrl+C` を押します。

対応確認済みはChromium系ブラウザです。Chrome最新版を推奨します。FirefoxとSafariは未確認です。

## データ更新

手動更新:

```powershell
.\Update-Data-Now.cmd
```

または:

```powershell
python update_data.py
```

処理順:

1. J-Quants、EDINET、許可済みWeb、CSVを取得
2. 共通Schemaへ正規化
3. 前回データと意味差分を統合
4. データ品質チェック
5. 評価式v1、Risk、Hard Exclusionを実行
6. 正式ランキングとローカル画面用データを再生成
7. 更新レポートとログを保存

保存先:

- `data/private/normalized/canonical.json`
- `data/private/derived/ranking.json`
- `data/private/read-model/app.json`
- `data/private/reports/latest-update.json`
- `data/private/logs/`
- `data/private/backups/`

更新は再実行可能です。同じ事実を再取得しても重複しません。失敗時は最後の正常データを維持し、架空値へ切り替えません。

## データ提供元

- J-Quants API v2: 上場銘柄マスタ、調整済み日足、財務サマリー。契約権限で取得できる範囲だけを使用
- EDINET API: 公式提出書類一覧。XBRL本体の本番正規化は未完成
- 所有者CSV: 正当に取得した価格、配当、財務、企業行動の補完
- 証券会社CSV: SBI・楽天・マネックスは実ヘッダー検証前のため無効。推測マッピングしない
- Web: `config/web_sources.json` の許可済みHTTPS CSV/JSONだけ。HTMLスクレイピングはしない

Yahoo!ファイナンスは公式ヘルプで自動取得と再利用が禁止されているため、取得元には使用しません。

## ポートフォリオと暗号化

保有情報とウォッチリストはブラウザの `localStorage` に平文ではなく暗号文として保存されます。

- PBKDF2-SHA-256、250,000回
- AES-256-GCM
- パスフレーズと復号鍵は保存しない
- 暗号化バックアップをJSONで出力・復元可能
- 通貨は換算せず分離
- 実データで年間配当が取得できた銘柄は、その値をKPIへ使用
- 未取得配当はゼロにせず、KPIへ含めない

パスフレーズを忘れた場合は復元できません。ブラウザデータを消す前、PC移行前、重要な変更後には、設定画面から暗号化バックアップを保存してください。消去は設定画面の二重確認から行います。

## GitHub Pages

公開ビルド:

```powershell
python scripts\build_site.py
```

`dist/` には方法論とアプリシェルだけを含みます。`data/private/`、APIキー、実在企業データ、保有情報は含めません。公開版は実データ未取得と明示し、合成データを表示しません。

公開手順:

1. 専用ブランチで変更
2. Pull Requestを作成
3. CIのPython、JavaScript、Windows launcher、公開境界テストをすべて通す
4. `main` へレビュー経由でマージ
5. Repository Settings → Pages → SourceでGitHub Actionsを選択
6. `Deploy GitHub Pages` の完了を確認

`main` への直接pushは禁止です。

## テスト

```powershell
python scripts\validate_data.py
python -m unittest discover -s tests -v
python scripts\build_site.py
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\tests\windows\test_start_app.ps1
```

JavaScript:

```powershell
node --test tests\js\*.test.mjs
```

最新結果は [最終検証記録](docs/operations/FINAL_VALIDATION_2025-11-05.md) を参照してください。

## 主要ディレクトリ

```text
Book/                 永久仕様、ADR、Decision Log、Open Questions
config/               評価式、Risk、Hard Exclusion、Provider設定
data/private/         非公開の実データ、ランキング、ログ、バックアップ
dividendos/           Provider、正規化、共通Schema、評価、更新処理
docs/                 Design Bible、Architecture、運用、検証記録
assets/               ブラウザUI、暗号化保管庫、PWA
tests/                Python、JavaScript、Windows launcherテスト
```

## 未完成・制約

- 現在確認できたAPI権限では長期価格履歴、配当専用API、企業行動が不足
- EDINET XBRL本文の完全な概念正規化は未完成
- 定性Hard Exclusionの一次資料監視は未完成
- 銀行・証券・保険・その他金融はv1のCompany Quality対象外
- J-REIT、ETFは別モデル未承認
- 正式バックテスト規約と実装は未完成
- 税引後配当、為替換算、特別配当の正式規約は未完成
- SBI・楽天・マネックスCSVは実ヘッダー提供まで無効
- 実データのGitHub Pages公開権限は未承認
- 自動更新タスクの初回登録は利用者が行う必要あり

未取得と未完成は画面上で明示します。これらを完成済みとは扱いません。

## 重要文書

- [AGENTS.md](AGENTS.md)
- [Investment Constitution](Book/Volume01_Foundation/INVESTMENT_CONSTITUTION.md)
- [Design Bible](docs/DIVIDENDOS_DESIGN_BIBLE.md)
- [Software Architecture & Specification](docs/DIVIDENDOS_SOFTWARE_ARCHITECTURE_AND_SPECIFICATION.md)
- [評価式v1](docs/SCORING_V1.md)
- [Open Questions](Book/OPEN_QUESTIONS.md)
- [Operations Runbook](docs/operations/RUNBOOK.md)

DividendOSは投資助言を提供せず、表示情報の正確性、完全性、将来の配当を保証しません。
