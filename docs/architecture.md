# puyoLoop 設計ドキュメント

## 概要
- 目的：Windows11 のブラウザで動作するぷよぷよ風落ち物パズルゲーム
- ターゲット：家族
- テイスト：ポップで可愛く

## アーキテクチャ
- バックエンド：Python 3.11 / FastAPI / SQLite(SQLAlchemy)
- フロントエンド：HTML / CSS / JavaScript（Canvas 2D、vanilla。Next.js は後期検討）
- デプロイ：Docker / Render
- CI：GitHub Actions（ruff → pytest(coverage 80%) → Playwright）

## ディレクトリ構成
```
puyoLoop/
├── backend/
│   ├── app/
│   │   ├── main.py        → FastAPI エントリ
│   │   ├── config.py      → 設定値集約
│   │   ├── models.py      → users / computers / scores
│   │   ├── schemas.py     → Pydantic スキーマ
│   │   ├── api/           → API エンドポイント
│   │   ├── game/          → ゲームロジック（board/logic/ai/judge）※次フェーズ
│   │   └── db.py
│   └── tests/             → pytest テスト
├── frontend/
│   ├── static/            → HTML / CSS / JS（Canvas）
│   └── tests/             → Playwright テスト
└── docs/                  → 本ドキュメント
```

## データ設計
### users
| 項目 | 型 | 備考 |
|---|---|---|
| id | integer | PK |
| name | string(50) | 一意 |
| created_at | datetime | |

### computers
| 項目 | 型 | 備考 |
|---|---|---|
| id | integer | PK |
| difficulty | integer | 1〜5 |
| level_name | string(30) | |
| created_at | datetime | |

### scores
| 項目 | 型 | 備考 |
|---|---|---|
| id | integer | PK |
| user_id | integer | FK → users.id |
| difficulty | integer | 1〜5 |
| score | integer | |
| result | string(10) | win / lose / draw |
| played_at | datetime | |

※ ハイスコア=プレイヤー毎管理のため scores テーブルを追加した。

## API設計
- `GET  /`              起動確認
- `GET  /api/health`    ヘルスチェック
- `GET  /api/scores?difficulty=1&limit=10`  ハイスコア上位一覧
- `POST /api/scores`    スコア記録
- `GET  /api/game`      ゲーム概況確認（次フェーズで拡張）

予定（次フェーズ）
- `GET  /users` / `POST /users`
- `GET  /computers`
- `GET  /scores/{user_id}/best`

## テスト方針
- pytest：board消去 / 連鎖 / AI / API（バックエンド、カバレッジ80%以上）
- Playwright：スタート画面→ゲーム→ハイスコア表示のE2E
- GitHub Actions：CIで自動実行

## ロードマップ
1. 骨格一式（本ドキュメント、AGENTS.md、Docker、CI） ← 現フェーズ
2. スタート画面（難易度5段階・ハイスコア表示）
3. ゲーム開始画面
4. ゲーム進行（盤面・落下・回転・消去・連鎖）
5. コンピュータAI実装
6. 勝敗判定
7. 勝敗演出
8. スタート画面へ戻る（ループ）

## 開発ルール
- AI がコード生成、人間がレビュー
- ライブラリは最新版
- 勝手なリファクタ禁止
- コードは AGENTS.md の規約に従う