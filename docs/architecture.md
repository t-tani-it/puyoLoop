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
- `GET   /`                             フロントエンド静的配信（index.html / css / js）
- `GET   /api/health`                   ヘルスチェック
- `POST  /api/users`                    ユーザー登録（name）→ user_id 返却
- `GET   /api/users`                    ユーザー一覧
- `POST  /api/game/start`               ゲーム開始（difficulty / player_name）→ 盤面・ピース・NEXT
- `POST  /api/game/{id}/move`           プレイヤーの一手（col / rotation / color / color2）を配置
- `GET   /api/game/{id}?after_seq=N`    CPU進行の取得（ポーリング用・N以降の未達手を返す）
- `GET   /api/scores?difficulty=1&limit=10`  ハイスコア上位一覧
- `POST  /api/scores`                   スコア記録
- `GET   /api/computers`                コンピュータ一覧（予定）

## CPU同時進行（ポーリング方式）
- サーバ内蔵クロック（`time.monotonic`）で CPU を**定期自動進行**させる。
  - 速度は難易度別固定間隔（1=1400 / 2=1200 / 3=1000 / 4=850 / 5=700ms）
- フロントは **200ms ポーリング**で `GET /api/game/{id}?after_seq=N` を呼び、
  未達の CPU 手を **1手ずつ欠落なく**再生する（WebSocket/SSE は不使用）。
- CPU 手は `computer_move_log` に seq 付きで記録され、レスポンスは `computer_moves` で返る。
  クライアントは次に読む seq を ACK として送るため、応答が失われても手は飛ばない。
- CPU 手の積み残しが **140秒** に達したら**引き分け**扱い（`CPU_BACKLOG_DRAW_SEC`）。
- プレイヤーと CPU は共有 `color_queue` を別カーソルで消費する（色の取り合いが起きない）。

## データ設計（備考）
- ACTIVE_GAMES はインメモリ管理（再起動で消える）。永続化は将来対応。
- `POST /api/game/start` のレスポンスに `player_piece` / `player_next` / `computer_next` を含む。
- `POST /api/game/{id}/move` はプレイヤーの手のみを処理し、CPU はポーリング側で進行する。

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