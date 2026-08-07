# puyoLoop AGENTS.md（プロジェクト永続ルール）

## 概要
このプロジェクトは、Windows11 のブラウザで動作する「ぷよぷよ風 落ち物パズルゲーム」を
目的とした AI駆動開発システムである。
OpenCode はこの AGENTS.md を参照して作業を行う。

- ゲーム形態：Webアプリ（バックエンド FastAPI / フロントエンド HTML+CSS+JS(vanilla)）
- ターゲットユーザー：家族（本PCのブラウザで遊ぶ）
- テイスト：ポップで可愛く

## 開発環境
- OS：Windows を前提とする
- Python：3.11
- GPU：使用しない（Webアプリのため不要）
- GitHub を使用してバージョン管理を行う（ブランチ：main）

## セキュリティ・公開禁止情報
以下の情報はコード・設定ファイル・ログに絶対に含めないこと：
- ローカルパス（例：C:\Users\...）
- APIキー
- GitHub 操作に必要な個人IDやトークン
- 認証情報全般

## GitHub 運用ルール
- ブランチ：main を使用する
- コミット：簡潔なメッセージで行う
- コード生成・修正時は公開禁止情報が含まれていないか必ずチェックする
- GitHub へ push する前に、禁止情報が含まれていない場合は
  「公開禁止情報は含まれていません」と表示すること

### GitHub 認証・リポジトリ方式（確定済み）
- 認証は **HTTPS方式 + gh CLI** で行う（SSH やトークン直書きは用いない）
- リポジトリは **public** で作成する
- 既存運用：`https://github.com/t-tani-it/puyoLoop`（public）
- 認証情報（URL・トークン）はコードや AGENTS.md に直接記述しない
- 作成コマンド例：`gh repo create <name> --public --source . --remote origin`

### ハンドオーバー運用（フェーズ完了時・必須）
- フェーズ完了時に **`docs/handover.md`** を必ず更新する
- 記載内容：方針（計画）→ 実装（実行）→ 結果 → 残タスク → 実行コマンド
- これにより、人間と AI エージェントの双方がコンテキスト0%からでも再開できる

## 技術スタック
- Python 3.11
- FastAPI
- SQLite（SQLAlchemy）
- uvicorn
- HTML / CSS / JavaScript（Canvas 2D、vanilla。Next.js は後期検討）
- pytest / Playwright / ruff
- Docker / GitHub Actions / Render

## ディレクトリ構造
```
puyoLoop/
├── backend/
│   ├── app/
│   │   ├── main.py        → FastAPI エントリ
│   │   ├── config.py      → 設定値集約
│   │   ├── models.py      → users / computers / scores
│   │   ├── schemas.py     → Pydantic スキーマ
│   │   ├── api/           → API エンドポイント
│   │   ├── game/          → ゲームロジック（board/logic/ai/judge）
│   │   └── db.py
│   └── tests/             → pytest テスト
├── frontend/
│   ├── static/            → HTML / CSS / JS（Canvas）
│   └── tests/             → Playwright テスト
└── docs/                  → 設計ドキュメント
```

## コーディング規約

### 1. ファイル先頭コメント（必須）
各ファイルの冒頭に以下をコメントとして記載すること：
- このファイルの目的（Why）
- 実装する機能の仕様（What）
- 前提条件・依存関係（Assumption / Dependencies）
- 入出力の定義（I/O）
- 注意点（Caution）
- 今後の拡張ポイント（Future Work）
- 変更履歴（Change Log）

※コメントは「読み手が5秒で概要を理解できる密度」で記載すること。

### 2. 設定値ブロック（コード冒頭）
- 設定値はコード冒頭にまとめること
- 設定値は辞書または定数として定義すること
- 設定値の意味をコメントで簡潔に説明すること
- 設定値は config.py / config.ts に集約すること

### 3. 関数構成（コード本体）
以下の構造で関数を実装すること：
- `main()`: 全体の流れを管理する
- `validate_input()`: 入力チェック
- `execute_logic()`: ビジネスロジック
- `format_output()`: 出力整形
- 必要に応じて utility 系関数を追加する

※関数は「単一責務」で設計すること
※関数は副作用を避けること
※型ヒント必須

### 4. コード内コメント（適時）
- なぜこの処理が必要なのか（意図）
- なぜこの順番なのか（理由）
- なぜこのアルゴリズムを選んだのか（背景）
- 例外処理の理由

※コメントは「処理の意図」を中心に記載し、冗長な説明は避ける。

### 5. 出力形式
- 読みやすい構造化されたコード
- Python の場合は PEP8 準拠
- 関数ごとに簡潔な docstring を付与すること
  - 何をする関数なのかを一言で要約/説明する（最初の1行）
  - 詳細説明を明確に書く
  - 引数・戻り値・例外を明確に書く
  - 副作用を必ず書く（Side Effects）
  - 使用例を書く（Examples）
  - docstring と型ヒントを矛盾させない
  - コメントは「なぜ」を書く。docstring は「何を」を書く
- ファイル生成時は既存構造を尊重すること
- 例外処理は明示的に書くこと

## AI開発ルール
- AI がコード生成を担う
- 人間がレビューする
- ライブラリは最新版を使用する
- 勝手なリファクタは禁止する

## ビルド・実行・テスト
- API起動：`uvicorn app.main:app --reload`（backend/ 配下）
- テスト：`pytest`（backend/ 配下）
- Lint：`ruff`
- E2E：Playwright（frontend/ 配下）
- カバレッジ：80%以上（バックエンド / pytest 対象）

## 注意点
- RAG は使用しない
- ハイスコア記録・表示を実装する
- 勝敗演出を実装する
- 難易度は5段階（1〜5）とする
- テスト用スクリプトは各ディレクトリ内に配置する

## OpenCodeへの指示
- コード生成時はこの規約に従うこと
- 新規ファイルは適切なディレクトリに配置すること
- 修正時は差分を明確に示すこと