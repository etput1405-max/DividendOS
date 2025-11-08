---
document_id: DIVIDENDOS-DESIGN-BIBLE
title: DividendOS Design Bible
version: 1.1
status: Stable
knowledge_quality_level: Stable
owner: Chief Product Architect
author: DividendOS Architecture
created: 2025-11-03
last_updated: 2025-11-03
review_required: true
review_date: 2026-11-03
approval_status: Approved
confidence_level: High
supersedes: null
superseded_by: null
related_adrs: [ADR-0001, ADR-0003, ADR-0004, ADR-0005]
related_requirements: [BUS-REQ-001, SCORE-REQ-001, SCORE-REQ-002, RISK-REQ-001]
related_specifications: [CONST-001, ARCH-SPEC-001]
---

# DividendOS Design Bible

This is the product philosophy and domain-boundary specification. It is
subordinate to `AGENTS.md` and the
[Investment Constitution](../Book/Volume01_Foundation/INVESTMENT_CONSTITUTION.md).
Conflicts are handled according to `AGENTS.md`.

## Mission

DividendOSは、日本株配当投資家のための長期資産形成OSである。

目的は、配当収入を最大化しながら長期で減配リスクを抑え、再現性の
高い投資判断を提供すること。株価予想アプリではない。

## 投資哲学

Company Quality（企業品質）とBuying Opportunity（買いタイミング）を
完全に分離する。入力データ、計算、テスト、表示上の意味を混在させない。

Hard Exclusion、2つのスコア、Risk Engineはそれぞれ別の判断軸である。
高スコアは除外条件や警告を打ち消さない。

## KPI

優先順位は以下とする。

1. 年間配当収入
2. 配当成長率
3. 減配率
4. 総リターン

年間配当収入は原則として
`保有株数 × 1株当たり年間配当` の合計で計算する。税引前・税引後、
為替換算日、予想配当の定義はTBD。

より詳細なKPI候補はRequirements RegistryとProduct Areasで管理し、正式な
計算規約が確定するまで本仕様へ推測値を追加しない。

## Company Quality — 600点

企業そのものを評価し、株価を参照しない。株価、PER、PBR、配当利回り
などの市場評価データをCompany Qualityへ入力してはならない。

評価候補は配当継続性、配当成長率、EPS成長、ROE、ROIC、営業利益率、
FCF、自己資本比率、有利子負債、配当性向、業界順位、競争優位性、
景気耐性。

内訳、配点、観測期間、欠損値ポリシー、業種別調整はTBD。合計上限は
600点で固定する。

## Buying Opportunity — 400点

Company Qualityから独立し、現在の買いタイミングを評価する。

評価候補はPER、PBR、EV/EBITDA、配当利回り、企業自身の過去平均との差、
過去10年レンジ、割安率。市場平均との差ではなく同一企業の歴史との
比較を中心とする。

内訳、配点、異常値処理、赤字時の倍率処理、履歴不足時の扱いはTBD。
合計上限は400点で固定する。

## Risk Engine

Risk Engineはスコアから独立し、減点せず警告を返す。

警告候補は減配・無配、利益/FCF悪化、配当性向、債務、資金繰り、金利、
景気循環、資源、為替、集中、規制、訴訟、不祥事、会計、監査、経営者、
希薄化、買収、退職給付、地政学、技術、災害、サイバー、業界構造、
イベント。可能な限り`risk_id`、category、severity、confidence、
evidence、detected_at、expires_at、source、affected_metrics、
monitoring_actionを持たせる。

severityの判定閾値、警告の解除条件、情報鮮度はTBD。

## Hard Exclusion

Hard Exclusionはすべてのスコアとランキングより優先する。

- 無配予定
- 上場廃止予定
- 継続企業の前提に疑義
- 重大粉飾
- 重大会計問題
- 極端な財務悪化
- 監査意見不表明または重大な限定
- データ信頼性が著しく低い状態
- 投資対象外として正式指定された銘柄

各ルールは機械判定可能なID、判定結果、根拠、基準日、説明を持つ。
具体的な閾値と情報源はTBD。1件でも該当すればランキング対象外とする。

## AIの役割

AIは保存済みの根拠を説明するだけである。スコア、内訳、Risk、
Hard Exclusion、適格性、欠損値を決定または変更してはならない。
AIがなくても全評価が再現可能でなければならない。

## データ設計

取得、raw保存、正規化、評価、表示を分離する。

推奨フロー：

`acquisition -> raw -> provenance -> normalization -> validation -> derived
metrics -> hard exclusion -> company quality -> buying opportunity -> risk
engine -> publication -> UI -> optional AI explanation`

- JSONとCSVから再現できること。
- 外部API固有の形式を評価ロジックへ漏らさないこと。
- source、対象期間、取得日時、変換バージョンを記録すること。
- 最終正常データを、取得失敗や不正データで上書きしないこと。
- サンプルデータと本番データを明確に識別すること。

本番データ提供元、利用規約、更新頻度、訂正処理はTBD。

## スコアリング設計

- ルールベースかつ決定論的であること。
- 同じ入力・設定・バージョンから同じ結果を返すこと。
- 上限とルールIDは設定ファイルで管理すること。
- Company QualityとBuying Opportunityを別関数・別入力で計算すること。
- Risk Engineはスコアオブジェクトを書き換えないこと。
- Hard Exclusionをランキング適格性より先に評価すること。

正式な計算式とコンポーネント配点はTBD。

## UI構成

- Dashboard
- Ranking
- Company Detail
- Portfolio
- Watchlist
- Backtest
- Coverage
- Settings

現状はDashboard相当の基礎画面のみ実装済み。他画面の情報設計、
ナビゲーション、URL設計はTBD。

## テスト方針

Score、Risk、Portfolio、Data、Backtestの重要ロジックにテストを書く。

最低限、上限、スコア独立性、除外優先、Risk非干渉、欠損値耐性、
決定性を検証する。未実装機能に偽の成功テストを作らない。

## GitHub運用方針

- `main`へ直接pushしない。
- 専用ブランチとPull Requestを使う。
- GitHub Actionsのテスト成功をマージ条件にする。
- `main`のbranch protection/rulesetを有効化する。
- データ更新はレビュー可能なPull Requestにする。
- GitHub Pagesはテスト済みの`main`から公開する。

## ロードマップ

1. Sprint 1 — 基盤
2. Sprint 2 — Ranking
3. Sprint 3 — Company Detail
4. Sprint 4 — Scoring Engine
5. Sprint 5 — Risk Engine
6. Sprint 6 — Portfolio
7. Sprint 7 — Backtest
8. Sprint 8 — Data Update
9. Sprint 9 — Optimization
10. Sprint 10 — Release

詳細な完了条件は`docs/ROADMAP.md`に記載する。

## 未決事項

- Company Qualityの正式な内訳、配点、式、観測期間
- Buying Opportunityの正式な内訳、配点、式、履歴不足時の扱い
- Risk Engineのseverity、閾値、解除条件、情報鮮度
- Hard Exclusionの数値閾値、証拠基準、情報源
- 本番データ提供元、ライセンス、更新頻度、訂正方法
- 年間配当収入の税・為替・会社予想と実績の扱い
- サポートする証券種別、市場、通貨
- Portfolioデータの保存場所と暗号化
- Backtestの税、手数料、上場廃止、バイアス対策
- AI説明機能を導入するか、および根拠引用方式
- 各画面のURL・情報設計・アクセシビリティ基準
