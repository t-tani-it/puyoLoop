# puyoLoop

Windows11 のブラウザで動作する「ぷよぷよ風 落ち物パズルゲーム」Webアプリケーションです。家族で楽しく遊べることを目的とします。

## 概要
- バックエンド：Python 3.11 / FastAPI / SQLite
- フロントエンド：HTML / CSS / JavaScript（Canvas 2D、vanilla）
- テスト：pytest / Playwright / GitHub Actions（カバレッジ80%以上）
- デプロイ：Docker / Render

## 主な機能
- 対戦モード：プレイヤー vs コンピュータ（難易度5段階）
- ゲーム進行：自動落下・キーボード/ボタン操作（←→移動・回転・ソフトドロップ・即落下）
- NEXTぷよプレビュー（2組）と2個別色ピース
- CPU同時進行：サーバ内蔵クロックで定期自動進行、フロント200msポーリングで1手ずつ再生
- 勝敗演出：おじゃま配信・死滅優先判定・結果オーバーレイ（再開/スタート画面へループ）
- ハイスコア自動保存・ランキング表示

## 必要環境
- Python 3.11
- Node.js（フロントエンドの Playwright 用）

## セットアップ
### バックエンド
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

ブラウザで http://127.0.0.1:8000 を開いて遊べます。

### テスト
```bash
cd backend
pytest
ruff check .
```

### フロントエンド（Playwright）
```bash
cd frontend
npm install
npx playwright install
npx playwright test
```

## ライセンス
MIT