# puyoLoop ハンドオーバーメモ

## 目的
このファイルは、フェーズ完了時の状況・実装内容・残タスクを記録する。
人間とAIエージェントの双方が、コンテキスト0%の状態からでも再開可能にする。

## 更新ルール
- **フェーズ完了時**に必ず本ファイルを更新する
- 内容: 方針(計画) → 実装(実行) → 結果 → 残タスク → 実行コマンド
- マスターAGENTS.md / プロジェクトAGENTS.md の「ハンドオーバー運用」ルールに従う

---

## プロジェクト概要
- Windows11 ブラウザで動く「ぷよぷよ風 落ち物パズル」Webアプリ
- バックエンド: Python 3.11 / FastAPI / SQLite(SQLAlchemy)
- フロントエンド: HTML/CSS/JS(vanilla Canvas)。Next.js は後期検討
- テイスト: ポップで可愛く。ターゲットユーザー: 家族
- 勝敗方式: B（おじゃまぷよ対戦）で確定

## GitHub運用（確定済み）
- リモート: `https://github.com/t-tani-it/puyoLoop`（**public**）
- 認証: **HTTPS方式 + gh CLI**。ブランチ: main
- ユーザー: t-tani-it / コミットメール: t-tani-it@users.noreply.github.com
- GitHubリポジトリ作成時は `--public` を指定

---

## フェーズ状況

### 1. 骨格一式
- 状態: 完了
- 内容: AGENTS.md, README, .gitignore, Docker(backend/frontend), docker-compose, CIワークフロー, docs/architecture.md

### 2. ゲームロジック / アプリ基盤
- 状態: 完了
- 内容: config / db / models / schemas / main + game/(board piece logic judge ai game)

### 3. ゲーム・ユーザー・スコアAPI
- 状態: 完了
- 内容: api/{game,health,scores,users}、requirements/pyproject/pytest.ini/Dockerfile

### 4. フロントエンド
- 状態: 完了
- 内容: static/(index html css js) スタート画面・ゲーム画面、Playwrightテスト

### 5. テスト整備
- 状態: 完了
- 内容: backend/tests/ 一式。**39件成功、カバレッジ92.8%** / ruff通過 / Playwright3件成功

### 6. GitHub移管
- 状態: 完了
- 内容: リポジトリpublic作成・5分割コミット・push成功

### 7. ゲーム進行の本実装（ロードマップ4）
- 状態: 完了
- 内容:
  - バックエンド: `Game.lock_player_piece` / `_compute_landing` を新設し、2個組ピース（col+rotation+color）を盤上にロック配置。連鎖・スコア・おじゃま・コンピュータ応答は既存ロジックを再利用。
    - `api/game.py` の `move_game` をロック方式へ変更（配置不可能は敗北扱い）。
  - フロントエンド: `main.js` に自動落下（setInterval）+ 当たり判定 + キーボード操作（←→移動 / ↑回転 / ↓ソフトドロップ / Space即落下）+ 2個組ピース描画を実装。色は0〜3からランダム供給。
  - `index.html` にソフトドロップボタンとキー操作ヒント、`style.css` にヒント用スタイルを追加。
- 結果:
  - バックエンド: **44件成功、カバレッジ92%** / ruff通過
  - E2E: Playwright **6件成功**
  - 動作確認: 回転90°配置で2セル挿入を実機APIで確認
- 残タスク: ロードマップ5以降へ。

### 8. 勝敗判定の本実装（おじゃ配信・均等配分・死亡優先）
- 状態: 完了
- 内容:
  - `game/judge.py`: `decide_result` を死亡優先に改修（player_dead→lose / computer_dead→win / 両方→draw / 死亡なしはスコア比較）。`column_raises_above_top` を追加。
  - `game/game.py`: おじゃ配信を「上から降る／**全列へ均等配分**」方式に改修。`_apply_garbage` / `_stack_top` を実装し、列高さが最上部を超えたらその盤面を死亡扱い。`player_dead` / `computer_dead` 属性を追加し、`_update_over` で終了を決定。
  - `apply_computer_turn` でコンピュータの連鎖が**プレイヤーへおじゃを配信**するよう追加（従来は未実装）。
  - `api/game.py` `move_game`: 配置不可能時 `player_dead=True` にして lose を返す。
  - `Game.result()` は死亡優先を返す。
- 結果:
  - バックエンド: **55件成功、カバレッジ93.79%** / ruff通過
  - おじゃの配信タイミングは配置完了後のみ（操作途中では降らない構造を保証）
- 残タスク: ロードマップ7（勝敗演出）・5（AI強化）以降へ。

### 9. フロント演出・自動保存・ループ（ロードマップ7/8 ほか）
- 状態: 完了
- 内容:
  - `index.html`: 結果オーバーレイ（`#result-overlay` / `#result-label` / `#result-score` / 再開・もどる）を追加。
  - `css/style.css`: 結果演出のアニメーション（overlay fade-in / panel pop-in、win/lose/draw 配色）を追加。
  - `main.js`:
    - 状態に `userId` / `computerBoard` を追加し、**コンピュータ盤面を描画**（従来は空盤面表示）。
    - `ensureUser()` をゲーム開始時に呼び `userId` を保持し、**ゲーム終了時に `POST /api/scores` で自動保存**。
    - `showResult()` で勝敗演出オーバーレイ表示、`restartGame()` / `returnToStart()` で**再開・スタート画面ループ**を実装。
- 結果:
  - E2E: Playwright **9件成功**
  - バックエンドは変更なし（scores/users API を既存フロントから利用）。ベース: **55件成功、カバレッジ93.35%** / ruff通過
- 残タスク: ACTIVE_GAMES の永続化（後ほど調整）、コンピュータAI強化（ロードマップ5）。

### 10. ぷよぷよエンジン機能調査（盤面〜NEXTぷよ）
- 状態: 調査完了（実装変更なし）
- 内容: ゲームエンジンとして下記13項目をコードレビューで評価した。
  - 実装済み: 盤面(Board 13x6) / ぷよ位置(Piece) / 落下 / 回転(0/90/180/270) / 衝突 / 4個以上判定(DFS) / 消去 / 再落下(gravity) / 連鎖(resolve_chain) / おじゃま(全列均等配分) / 得点 / ゲームオーバー(死亡優先)
  - **未実装: NEXTぷよ**（次ぷよプレビュー・ぷよキューが無い。spawnPiece が即時ランダム生成）
- 判明したギャップ（重要度順）:
  1. **NEXTぷよ未実装**（完全未実装）
  2. **1組の2個が同色固定**（本家は組ごとに2個別色にできる）
  3. **分裂着地が発生しない**（組は剛体として同時着底。前回定義の「片方先着地→他方が落下」は未実装）
  4. **壁キックなし**（回転が壁/床に阻まれ、接地回転が窮屈）
  5. **ゲームオーバー判定の非対称性**（コンピュータは間接判定のみ。スポーン直後の即死検知が弱い）
- 残タスク: NEXTぷよ実装・2色組・分裂着地・壁キックの対応可否は別途調整。

---

## Gitコミット履歴（5分割 → 追加分）
```
8d01664 feat: フロント自動落下・キーボード操作・2個組ピース
afdf62e feat: 2個組ピース配置（バックエンド）
5a7440b test: バックエンドテストとカバレッジ整備
86d052d feat: フロントエンド（スタート画面・ゲーム画面）
4814108 feat: ゲーム・ユーザー・スコアAPI
48eae31 feat: ゲームロジックとアプリ基盤
3847840 chore: プロジェクト骨格
```

---

## 残タスク（ロードマップ）
- [x] 4. ゲーム進行の本実装（自動落下・キーボード/操作での実対戦）
- [ ] 5. コンピュータAIの強化（連鎖予測）
- [x] 6. 勝敗判定の本実装（配信のおじゃま等）
- [x] 7. 勝敗演出（アニメーション）
- [x] 8. スタート画面へ戻るループ
- [x] ゲーム終了時の scores 自動保存（user 連動）
- [ ] ACTIVE_GAMES の永続化（インメモリのため）
- [x] コンピュータ盤面の描画反映（現在は空盤面表示）
- [ ] NEXTぷよ実装（次ぷよプレビュー・ぷよキュー）
- [ ] ぷよ組の2色化 / 分裂着地 / 壁キック（ギャップ対応可否を調整）

---

## 実行コマンド
- バックエンド起動: `backend/` で `& .venv\Scripts\python.exe -m uvicorn app.main:app --reload`
- テスト: `backend/` で `& .venv\Scripts\python.exe -m pytest tests`
- ruff: `& .venv\Scripts\python.exe -m ruff check app tests`
- Playwright: `frontend/` で `npx playwright test`
- venvパス: `puyoLoop\backend\.venv`（構築済み）
- push: `git -C <プロジェクトパス> push -u origin main`

## 留意点
- ACTIVE_GAMES はインメモリ（再起動で消える）
- usersテストは実DBを使い `utest_` prefix で毎回掃除
- 公開禁止情報（ローカルパス・APIキー・個人ID・認証情報）をコードに入れない
- official::u: 関数は単一責務・型ヒント・docstring・file header（AGENTS.md規約準拠）