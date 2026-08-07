# puyoLoop

Windows11 のブラウザで動作する「ぷよぷよ風 落ち物パズルゲーム」Webアプリケーションです。家族で楽しく遊べることを目的とします。

## 概要
- バックエンド：Python 3.11 / FastAPI / SQLite
- フロントエンド：HTML / CSS / JavaScript（Canvas 2D、vanilla）
- テスト：pytest / Playwright / GitHub Actions（カバレッジ80%以上）
- デプロイ：Docker / Render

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