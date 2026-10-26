<p align="center">
  <img src="charts/puyoLoopの遊び方と対戦フロー.png" alt="puyoLoopの紹介バナー">
</p>

# puyoLoop

Windows11 のブラウザで動作する「ぷよぷよ風 落ち物パズルゲーム」Webアプリ。
プレイヤー vs コンピュータの対戦（難易度5段階）、NEXTぷよプレビュー、CPU同時進行、
勝敗演出、ハイスコア自動保存つき。家族で楽しく遊べます。
（色6種: red/yellow/blue/green/purple/おじゃ、盤面 8列x15行）

## 起動手順（すでにセットアップ済みの場合）

1. backend へ移動
   `cd backend/`
2. サーバー起動
   `.venv\Scripts\python.exe -m uvicorn app.main:app --reload`
3. ブラウザで開く
   `http://127.0.0.1:8000`
4. プレイヤー名入力 → 難易度選択 → 「スタート」
5. 終了はターミナルで `Ctrl + C`

## 初回セットアップ（venv 未作成時のみ）
```bash
cd backend/
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
```

## テスト
```bash
cd backend/
.venv\Scripts\python.exe -m pytest tests
.venv\Scripts\python.exe -m ruff check app tests
cd ../frontend/
npx playwright test
```

## 必要環境
- Python 3.11
- Node.js（Playwright 用）

## ライセンス
MIT