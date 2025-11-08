# DividendOS

DividendOSは、高配当・連続増配・財務健全な日本株が割安になった機会を、実データと再現可能なルールから確認するローカルファースト投資判断アプリです。株価予想や短期売買ではなく、年間配当収入の長期的な成長を主要KPIとします。

- Company Quality：株価を使わず600点満点
- Buying Opportunity：企業自身の過去バリュエーションと比較して400点満点
- 投資優先指数：上記2スコアから表示する0～100点
- Risk Engine：スコアを変更せず警告・投資保留を表示
- Hard Exclusion：一次情報で確認済みの場合だけ、すべてのスコアより先に除外
- AI：根拠の説明だけを担当し、スコアを決定しない

最上位仕様は [AGENTS.md](AGENTS.md) です。投資原則は [Investment Constitution](Book/Volume01_Foundation/INVESTMENT_CONSTITUTION.md)、製品仕様は [Design Bible](docs/DIVIDENDOS_DESIGN_BIBLE.md) と [Software Architecture & Specification](docs/DIVIDENDOS_SOFTWARE_ARCHITECTURE_AND_SPECIFICATION.md) を参照してください。

## 現在の運用状態

2025年11月8日の実データ検証結果です。

| 項目 | 状態 |
|---|---|
| 評価対象 | 実在する上場会社4,418社 |
| ランキング | 15社を表示 |
| 評価式 | `dividendos-evaluation-v2.0.0` |
| 株価基準日 | 2025年8月15日 |
| 表示遅延 | 85日（無料プラン相当） |
| Company Quality / Buying Opportunity | 600点・400点を独立計算 |
| Hard Exclusion | 確認済みだけ除外。未確認だけでは除外しない |
| ランキング状態 | 現在の15社はすべて「要確認」 |
| 自動更新 | 初回実運行成功。Windowsタスクで毎日06:30、ログオン中に実行 |

取得不能な数値はゼロやサンプルで補完しません。「未取得」、データ信頼度、株価基準日、遅延日数、情報源を表示します。ランキングは投資推奨ではなく、追加調査の優先順位です。

## Windowsで起動する

ZIP版は、必ず最初に「すべて展開」してください。ZIPプレビュー内からは起動できません。

1. `Configure-API-Keys.cmd` を実行し、J-QuantsとEDINETのキーを入力します。
2. `Update-Data-Now.cmd` を実行します。
3. `Install-Automatic-Update.cmd` を一度だけ実行します。
4. `Start-DividendOS.cmd` をダブルクリックします。
5. 表示された `http://127.0.0.1:.../` がブラウザで開きます。

終了時は黒い起動画面で `Ctrl+C` を押すか、その画面を閉じます。サーバーは `127.0.0.1` だけで待ち受け、外部ネットワークには公開しません。配置パスに日本語や空白があっても起動できます。

PowerShellから直接起動する場合：

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\start_app.ps1
```

対応確認済みブラウザはChromium系です。ChromeまたはMicrosoft Edgeの最新版を推奨します。FirefoxとSafariは未確認です。

## APIキーの保存

APIキーは画面、ログ、ZIP、Git、公開成果物へ出力しません。Windowsユーザー環境変数を優先し、権限で拒否されるPCではWindows DPAPIの現在ユーザー暗号化を使って `data/private/secrets/` に保存します。DPAPIファイルは別PCやWindows再インストール後には復号できないため、必要ならキーを再入力してください。

保存状態だけを確認するコマンド：

```powershell
.\configure_api_keys.ps1 -Mode Status
```

## データ取得元と更新

| データ | 提供元 | 現在確認済みの範囲 |
|---|---|---|
| 上場会社一覧 | J-Quants API v2 | 利用可能 |
| 日足株価 | J-Quants API v2 | 未調整OHLC、無料プラン相当の遅延あり |
| 財務・会社予想配当 | J-Quants API v2 | 財務サマリーが利用可能 |
| 有価証券報告書・配当履歴 | EDINET API v2 | 文書一覧と正規化済み年次データ |
| 配当専用API | J-Quants | 現契約では利用不可 |
| 財務詳細API | J-Quants | 現契約では利用不可 |
| 所有CSV | CSV Provider | 共通Schemaへ正規化 |
| Web情報 | 許可済みHTTPS CSV/JSONのみ | `config/web_sources.json` の明示許可制 |

Yahoo!ファイナンスの自動スクレイピングは公式条件に適合しないため実装していません。

手動更新：

```powershell
.\Update-Data-Now.cmd
```

更新処理は、Provider取得、正規化、差分マージ、データ品質確認、評価、ランキング再生成、画面用データ生成を順に行います。更新前に最終正常データをバックアップし、失敗時も架空値へ切り替えません。

自動更新は `Install-Automatic-Update.cmd` で登録します。毎日06:30に、同じWindowsユーザーがログオンしている場合だけ実行します。API制限を守るため、履歴補完は1回最大5銘柄の再開可能な小分け処理です。

## データの保存場所

実データはすべてGit管理外の `data/private/` に保存します。

```text
data/private/normalized/canonical.json  共通Schema
data/private/derived/ranking.json       正式ランキング
data/private/read-model/app.json        ローカル画面用データ
data/private/reports/latest-update.json 最新更新結果
data/private/logs/                       更新監査ログ
data/private/backups/                    最終正常データのバックアップ
data/private/secrets/                    DPAPI暗号化APIキー
```

## ポートフォリオ、バックアップ、消去

ポートフォリオとウォッチリストは、ブラウザの同一オリジン保存領域へAES-256-GCM暗号文として保存します。鍵はPBKDF2-SHA-256（250,000回）でパスフレーズから導出し、パスフレーズと復号鍵は保存しません。

- 年間配当収入は取得済みの1株配当×保有株数で計算します。
- 通貨は合算しません。
- 未取得配当はゼロにせずKPIから除外し、警告します。
- 設定画面から暗号化バックアップを保存・復元できます。
- ブラウザデータ消去前やPC移行前にバックアップしてください。
- 保管庫の消去は設定画面の確認操作から行います。パスフレーズを忘れた場合は復元できません。

この実装は [ADR-0010](Book/Volume12_History_and_Decisions/ADR/ADR-0010-encrypted-browser-local-investor-workspace.md) と一致しています。

## GitHub Pages

公開用成果物を作るには：

```powershell
python scripts\build_site.py
```

`dist/` にはアプリシェル、評価設定、公開用のデータ未取得状態だけが入ります。J-Quants／EDINETの実データ、保有情報、APIキー、ログ、バックアップは含めません。GitHub Pagesには秘密を保持するバックエンドがなく、取得データの再配布権限も未承認だからです。

公開手順：

1. 専用ブランチをGitHubへpushします。
2. Pull Requestを作成し、すべてのCIを通します。
3. `main`へレビュー付きでマージします。
4. Repository Settings → Pages → Sourceで「GitHub Actions」を選択します。
5. `Deploy GitHub Pages` workflowの完了と公開URLを確認します。

`main`への直接pushは禁止です。公開Pagesは方法論・ローカル起動案内として利用し、実データランキングはWindowsローカル版で使用します。

公開済みURL：<https://etput1405-max.github.io/DividendOS/>
2025年11月8日にGitHub Actions、Pagesビルド、デプロイ、主要静的ファイルのHTTP 200、Chrome描画を確認済みです。公開版は設計どおり実データを含まない公開シェルです。

## テストとビルド

```powershell
python -m unittest discover -s tests -v
node --test tests\js\*.test.mjs
python scripts\validate_data.py
python scripts\build_site.py
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\tests\windows\test_start_app.ps1
```

2025年11月8日の結果：Python 96件成功（DPAPI統合1件はCodexの偽装ユーザー環境では明示的にスキップ）、JavaScript 16件成功、Windowsランチャー42項目成功、公開ビルド14ファイル成功。実ユーザー環境ではAPIキー2件の復号と公式API実呼び出しに成功しています。

詳細は [最終検証記録](docs/operations/FINAL_VALIDATION_2025-11-08.md) を参照してください。

## 主要ディレクトリ

```text
Book/          永久仕様、ADR、Decision Log、Open Questions
config/        スコア、Risk、Hard Exclusion、Provider設定
dividendos/    Provider、正規化、共通Schema、評価、ランキング
assets/        日本語UI、暗号化保管庫、PWA
data/private/  非公開の実データ、ランキング、ログ、バックアップ
docs/          Design Bible、Architecture、運用・検証記録
tests/         Python、JavaScript、Windowsランチャーテスト
```

## 既知の制約・未完成事項

- 無料プランの株価は約12週間遅延し、最新価格ではありません。
- 15銘柄はHard Exclusion一次証拠の一部が未確認のため、現在はすべて「要確認」です。
- 4828の最新会社予想配当は未取得で、予想配当利回りを表示しません。
- EDINETの全XBRL概念、訂正報告、企業行動、重大リスク一次証拠は段階的補完中です。
- 正式なポイント・イン・タイムのバックテスト規約は未承認のため、バックテストはブロック表示です。
- 税引後配当、為替換算、特別配当の正式規約は未決です。
- 実データをGitHub Pagesへ公開する権限は未承認です。
- 公開URLは稼働確認済みですが、実データランキングはライセンスと秘密情報の境界上、Windowsローカル版だけで利用できます。

未取得・未承認機能を完成済みとは扱いません。DividendOSは投資助言ではなく、表示情報の正確性、完全性、将来の配当や利益を保証しません。
