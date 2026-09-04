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
  3. **分裂着地が発生しない**（組は剛体の同時着底。後述C）
  4. **壁キックなし**（回転が壁/床に阻まれ接地回転が窮屈。後述D）
  5. **ゲームオーバー判定の非対称性**（コンピュータは間接判定のみ。後述E/F）

### 10.1 詳細なギャップ分析（各項目コード絡み）
- **A. NEXTぷよ（完全未実装）**:
  - `spawnPiece()`（frontend/static/js/main.js:135）が直前色をランダムで即生成し、NEXT欄もぷよキューも無い。
  - 実装には「次ぷよ色の予約」→ ロック後に次へスライド、の仕組みが必要。
- **B. 1組の2個が同色固定**:
  - `lock_player_piece`（backend/app/game/game.py:71）と `spawnPiece`（main.js:137）は組全体を単一 color として扱う。
  - 本家は組ごとに2個を別色にできる（例: 赤+青）。連鎖戦略の自由度が大幅に下がる。
- **C. 片方着地でも組が「分裂」しない（剛体落下）**:
  - 落とす組は常に2個そろって同時着地（`_compute_landing` game.py:82 が組全体で単一 base_row を決定）。
  - 前回定義の「片方が先に着地し、もう片方が落ちる」分裂は発生しない。1個が浮遊状態でハードロックされる。
  - ただし再落下（logic.py:74 `_gravity`）は列単位下詰めのため、消去後の孤立ぷよの落下は正常。
- **D. 回転の壁ずらし/接地キック（ウォールキック）なし**:
  - 回転時、新しい位置が壁・床にはみ出すと回転失敗（piece.py offset が負列、main.js:248 `canPlace`）。
  - 本家は近傍を試す壁キックがあるが未実装。縦→横の接地回転が窮屈。
- **E. ゲームオーバー判定の非対称性・即死検知**:
  - サーバ側 `is_game_over`（backend/app/game/judge.py:23）は「row0 が埋まっているか」で判定。
  - 「新スポーン地点で既に重なる」「出始めが溢れる」ケースは move まで検知できず、開始直後の即死（spawn 重視）が検知されない恐れ。
  - コンピュータは `drop_row` 満杯（game.py:141）or おじゃま受領（game.py:175）の間接判定のみ。`is_game_over(computer)` の直接チェック無し（実質同結果だが対称性が低い）。
- **得点の純正性（軽微）**: 得点 = 消去数 × 10 × 2^(chain-1)（logic.py:104）。連鎖の段差補正等はなし。機能的には成立。
- 残タスク: NEXTぷよ実装・2色組・分裂着地・壁キック・ゲームオーバー対称化の対応可否を調整。

### 11. コンピュータが動かないように見える問題の記録（原因調査と改善方針）
- 状態: 調査済み（実装は未着手）
- 症状: 対戦中にコンピュータ盤面が動いているように見えず、ぷよが配置されていないように感じる。
- 原因（複数が複合）:
  1. **プレイヤーロック直後の1手のみ**: `apply_computer_turn`（game.py）はプレイヤーがピースを配置した直後に1個だけ落とし、以降は相手の手が来るまで何も起こらない。
  2. **最山列のみの単純選択**: `ai.choose_move` は列高さだけを見て最も低い列を選ぶため、連鎖や戦略的な配置を考慮しない。
  3. **落下アニメーションなし**: フロントは配置結果だけを描画し、コンピュータのぷよが落下する動きが無いため「動いていない」印象になる。
- 改善方針（推奨実装順）:
  1. **コンピュータの落下アニメーションを見える化**: 配置前に落下演出を表示し、動いていることを体感できるようにする。
  2. **AI強化（連鎖考慮）**: `choose_move` に連鎖予測・評価を加え、より対戦らしい手を選ぶ。
  3. **定期手と交互進行感**: コンピュータが一定間隔で手を打ち、プレイヤーとの交互進行が伝わるようにする。
- 残タスク: 上記の順序で改善を実装し、ブラウザでの実際の動作を検証する。起動検証は次のコンテキスト再開時に実施。

### 11.1 コンピュータの落下アニメーションを見える化（ロードマップ5/AI強化の前提）
- 状態: 完了
- 内容:
  - バックエンド:
    - `schemas.py`: `GameResponse.computer_move: dict[str, int | None] | None = None` を追加（ゲーム開始時は None）。
    - `game/game.py`: `Game.computer_move` 属性を追加。`apply_computer_turn` で配置した `{col, color, target_row}` を保持（満杯時は target_row=None）。
    - `api/game.py`: `_to_response` で `computer_move=game.computer_move` を通す。
  - フロントエンド（main.js）:
    - `lockPiece` で `/move` 送信前に `prevComputerBoard = state.computerBoard`（コンピュータ手前の盤面）を退避。
    - レスポンスの `computer_move` があれば `animateComputerDrop(prevBoard, move, finalBoard)` を実行し、手前盤面を下地に `requestAnimationFrame` で 1行ずつ落下描画 → 着地後に `state.computerBoard = finalBoard` へ切り替え `render()`。
    - 状態に `computerAnimFrame` / `computerAnimating` を追加。`cancelComputerAnim()` を新設し、ゲーム終了・スタート戻り・再開時に割り込み停止。
- 結果:
  - バックエンド: **57件成功、カバレッジ93.63%** / ruff通過
  - E2E: Playwright **9件成功**
  - 実機API確認: `/move` レスポンスに `computer_move: {col:0, color:0, target_row:12}` を確認
  - ブラウザ実機: `http://127.0.0.1:8000` でコンピュータ盤面にぷよが落ちる動きを確認可能
- 残タスク: AI強化（連鎖考慮）・定期手と交互進行感の演出。

### 11.2 ルートURL改善・アニメ速度調整（落下アニメ見える化のフォロー）
- 状態: 完了
- 内容:
  - `backend/app/main.py`: ルート `/` を JSON 案内から `FileResponse(index.html)` へ変更（GameResponse 型注釈のため `response_model=None` + `Response` 型を使用）。`http://127.0.0.1:8000` を開くとゲーム画面へ到達可能になった。
  - `frontend/static/js/main.js`: `animateComputerDrop` の落下速度を「1フレーム1行」から「2フレーム1行」（frameCount カウンタ採用、13行で約0.5秒）へ調整。
  - `backend/tests/test_health.py`: `test_root_endpoint` を HTML 返却の検証に更新（従来は JSON メッセージを期待）。
- 結果:
  - バックエンド: **57件成功、カバレッジ93.48%** / ruff通過
  - E2E: Playwright **9件成功**
  - 実機確認: ルートで HTML（text/html・title puyoLoop）を返し、`/move` で `computer_move` を返すことを確認
- 備考: コンピュータが動くのは未だプレイヤーが一手を置いた直後のみ（「開始時のコンピュータ一手」「定期手」は選択のため対象外・残タスクのまま）。
- 残タスク: AI強化（連鎖考慮）・定期手と相互作用感の演出。

### 11.3 2個別色ピースとNEXTぷよ（残タスク: ギャップ対応）
- 状態: 完了
- 内容:
  - バックエンド:
    - `schemas.py`: `GameMoveRequest.color2: int | None = None` を追加（未指定時は単色組）。
    - `game/game.py`: `lock_player_piece(col, rotation, color, color2=None)` に拡張。計算した2セルの1個目へ `color`、2個目へ `color2`（未指定なら color）を配置。既存呼び出しは無変更で後方互換。
    - `api/game.py`: `move_game` で `payload.color2` を `lock_player_piece` へ渡す。
  - フロントエンド（main.js / index.html / style.css）:
    - ピースを `{row, col, rotation, color, color2}` に拡張し、降下中の2セルをそれぞれの色で描画。
    - `randomPair()` / NEXTキュー（`nextPieces`, 常に2組保持）を実装。`spawnPiece()` が先頭を取出し、ロック後の滑り出しに新2色組を補充。
    - `lockPiece` で `{col, rotation, color, color2}` を送信。
    - NEXT プレビュー用 Canvas を2つ追加（`next-canvas-1/2`）し、回転0（横並び）の2色組を `drawNextPieces()` で描画。
- 結果:
  - バックエンド: **60件成功、カバレッジ93.51%** / ruff通過
  - E2E: Playwright **10件成功**（NEXT Canvas存在確認を追加）
  - 実機API確認（TestClient）: `color2` 指定で `row12 = [None,...,1,3]`（col4=1 / col5=3）を確認
- 残タスク: NEXTぷよのキューを「2個」で実装（完全ランダム・同色あり）。ペアの2色化は対応済み。コンピュータ側は従来どおり単色のまま（今後のAI強化で検討）。

### 11.4 ギャップ項目のクローズ判断
- 状態: 完了（対応不要と確定）
- 内容: 調査項目のうち「**C. 分裂着地が発生しない（組は剛体の同時着底）**」は、剛体同時着地を仕様として維持する方針に決定しクローズ。実装変更なし。
- 残タスク: NEXTぷよ（対応済み）、2色組（対応済み）、壁キック（未対応）。

### 11.5 ルート配信の改善（http://127.0.0.1:8000 でCSS/JS/スコアが読めない問題）
- 状態: 完了
- 症状: `/` で開いたページが装飾なし（白背景・黒字）、スタートボタン反応なし、スコア取得不可。
- 原因: `/` は index.html を返すが、HTML内の参照 `css/style.css`・`js/main.js` は相対パスのため `/css/**`・`/js/**` を要求し、FastAPIは `/static` 配下のみ配信していた → **css/js が404** になり装飾・イベント登録・ハイスコア表示が機能しなかった。
- 内容:
  - `backend/app/main.py`:
    - ルートを「`@app.get("/")` の FileResponse 返却」から「`app.mount("/", StaticFiles(directory=get_static_dir(), html=True))`」へ変更。
    - `/static` マウントは後方互換のため維持。`/css/**`・`/js/**`・`/` が frontend/static から解決される。
    - APIルーター（/api/**）は静的マウントより先に登録済みのため競合しない。
    - 不要になった `FileResponse` / `Response` / `Path` の import を整理。
- 結果:
  - 実機確認: `/` 200(text/html) / `/css/style.css` 200(text/css, 4394B) / `/js/main.js` 200(17787B) / `/api/scores?limit=5` OK
  - バックエンド: 60件成功 / カバレッジ93.63% / ruff通過
  - E2E: Playwright 10件成功
- 残タスク: なし（配信問題解消）。

### 11.6 NEXTぷよ2組表示・CPU NEXT表示・CPU 2個組落下（共有色キュー化）
- 状態: 完了
- 方針: プレイヤーと CPU が同じ色を使うことを保証するため、ランダムな2個組の列を
  サーバ側で一括生成し、先頭組をプレイヤー・CPU の「そのターンの組」として共有する
  （CPU が先行しても色の取り合いにならない）。
- 実装:
  - `backend/app/game/game.py`:
    - `color_sequence` 注入可能な 共有 `color_queue` を追加。
    - `current_pair()` / `next_pairs(count)` / `advance_queue()` / `_ensure_queue()` を追加。
    - `apply_computer_turn(color, color2=None)` を2個組（Piece + `_compute_landing`）で実装。
      `computer_move` に `color2`・`rotation` も保持。
    - `_find_safe_move()`: AIの選定列に2個組が入らない場合、盤内に収まる代替手を探す。
  - `backend/app/schemas.py`: `GameResponse` に `player_piece` / `player_next` / `computer_next` を追加。
  - `backend/app/api/game.py`: そのターンの先頭組をプレイヤー・CPU に共通供給し、
    1ターン消費ごとに `advance_queue()`。レスポンスに next 系フィールドを反映。
  - `frontend/static/js/main.js`:
    - `spawnPiece()` をサーバ（`player_piece`）供給型へ変更（クライアント乱数はフォールバック）。
    - `state.computerNextPieces` 追加。`animateComputerDrop()` を2色・回転対応に拡張。
  - `frontend/static/index.html`: コンピュータ側に NEXT/NEXT2 用 Canvas（`next-canvas-c1/c2`）を追加。
- 結果:
  - バックエンド: **64件成功 / カバレッジ90.55% / ruff通過**
  - E2E: Playwright **11件成功**（CPU NEXT Canvas 存在チェックを追加）
  - 実機API確認: start で `player_piece`/`player_next`/`computer_next` 各2組返却。
    move 後の computer 盤面に2個組（例 row12: col0=1 / col1=0）が配置されることを確認。
- 残タスク: なし（本ギャップ対応は完了）。

### 11.7 CPU同時進行（サーバ内蔵クロック定期手＋フロントポーリング再生）
- 状態: 完了
- 方針（ユーザー承認済み）:
  - サーバ内蔵クロックで CPU を**定期自動進行**させ、フロントは **200msポーリング**で CPU の手を
    **1手ずつ欠落なく**再生する同時進行対戦を実装。WebSocket/SSE は**不使用**。
  - CPU はプレイヤーと同じ事前生成色列 `color_queue` を**別カーソル（player_index/cpu_index）で消費**。
    「各ターン」概念は廃止。
  - CPU 速度は難易度別固定間隔（1=1400 / 2=1200 / 3=1000 / 4=850 / 5=700ms）。
  - CPU 手の積み残しが **140秒** に達したら**引き分け**扱い（プルーニングは行わない）。
  - 分裂着地はクローズ済み（剛体同時着地を維持）。
- 実装:
  - `backend/app/config.py`: `CPU_INTERVAL_MS`（難易度別）・`CPU_BACKLOG_DRAW_SEC=140.0` を追加。
  - `backend/app/game/game.py`:
    - カーソル分離（`player_index`/`cpu_index`・`current_pair()`/`computer_pair()`/`player_next_pairs()`/`computer_next_pairs()`）。
    - 注入可能クロック `clock`（`time.monotonic`）。`advance_cpu(now=None)` を実装。初回は予約のみ、
      以後 `_next_cpu_at` 経過分をまとめて実行。各手の `at` は予定時刻を記録し catch-up 中は次手の下地にする。
    - `_last_sync_at` による140秒引き分け判定（catch-up 前に判定し CPU 盤面への大量降り積もりを防止）。
    - `computer_move_log`（seq/at/col/color/color2/rotation/target_row/両盤面/両スコア）・`pending_moves(after_seq)`・`check_backlog_draw(after_seq)`・`result()` の backlog_draw→draw 対応。
  - `backend/app/schemas.py`: `ComputerMoveResponse`・`GameResponse.computer_moves` を追加（`computer_move` は後方互換維持）。
  - `backend/app/api/game.py`: `GET /api/game/{id}?after_seq=N` を追加（N省略=0）。GET・POST /move の両方で
    `advance_cpu()`→`check_backlog_draw(after_seq)`。`POST /move` は **player手のみ**を処理（CPU内包しない）。
  - `frontend/static/js/main.js`:
    - `CONFIG.cpuPollMs=200`、`lastComputerSeq`/`computerMoveQueue`/`computerPlaying`/`computerScore`/`pendingResult` 追加。
    - `startGame()` でポーリング開始。`lockPiece` からCPUアニメ処理を撤去（player手のみ）。
    - `startCpuPolling()/stopCpuPolling()/pollGame()/playComputerQueue()/finishPendingResultIfIdle()` を追加。
    - 未再生手は FIFO キューへ積み、`animateComputerDrop` を連鎖実行（前手の結果盤面が次手の下地）。over 時は
      保留結果をキューの消化完了後に表示。
    - `finishPendingResultIfIdle()` は再生・キューがアイドルになった時のみ結果を出し、
      「over かつ未達手なし」のケースでも即時に結果を表示できるよう共通化。
    - テスト・デバッグ用に `window.__puyoState = state` を init で露出。
  - `frontend/tests/example.spec.js`: ポーリングE2Eテスト2件追加（lastComputerSeq 進行／over で結果
    オーバーレイに「勝利！」表示）。API を `page.route` の正規表現でモックし、実サーバ不要。
- 結果:
  - バックエンド: **73件成功 / カバレッジ91.41% / ruff全通過**
  - E2E: Playwright **13件成功**（新規2件＋既存11件）
- 残タスク: `docs/handover.md` のロードマップ欄の「定期手と交互進行感の演出」を完了へ更新。
  ACTIVE_GAMES の永続化・コンピュータAIの強化（連鎖考慮）・壁キックは引き続き未対応。

### 12. ぷよ画像6色化（purple追加）と盤面8列x15行への拡張
- 状態: 完了
- 内容:
  - 画像: `frontend/static/img/puyo/` に6枚（red/yellow/blue/green/purple/garbage.png）を配置。
  - **6色化**: 通常ぷよ5色（0=red/1=yellow/2=blue/3=green/4=purple）＋おじゃ。
    - `config.py`: `puyo_colors: 4→5`。
    - `game/game.py`: `_PALETTE_COUNT: 4→5`（共有色キューの生成範囲を拡張）。
    - `game/logic.py`: 色別の消去数配列を4固定→色数(base)動的に変更。
      旧実装では color=4（purple）の消去がスコア・ppurple計上に反映されないバグを解消。
    - docstring / ヘッダコメントの色範囲を「0〜4」へ更新（board/piece/game）。
  - **ぷよエリア拡張（8列x15行）**（ユーザー承認済み: 横8列x縦15行）:
    - `config.py`: `rows: 13→15` / `cols: 6→8`（visible_rows=14）。`main.js` CONFIG も同値へ。
    - `index.html`: canvas width 180→240 / height 390→450（NEXT枠は60pxのまま）。
    - `css/style.css`: `#game-screen max-width` 520→620px（盤面240pxx2+gap を収める）。
  - フロント: `CONFIG.colors` に purple 追加、`puyoImages` に `4: "/img/puyo/purple.png"` 追加。
    `init()` から `preloadPuyoImages()` を呼び出し（前回定義のみで未呼び出しだった残タスクを解消）。
- 結果:
  - バックエンド: **74件成功 / カバレッジ91.58% / ruff全通過**
  - E2E: Playwright **13件成功**
  - 実機確認: `/img/puyo/purple.png` 200(1602736B)、start API で player_board 15 x 8 と色0〜4のplayer_pieceを確認
- 残タスク: コンピュータAIの強化（連鎖考慮）・壁キック・ACTIVE_GAMES 永続化は従来どおり未対応。

### 13. ぷよ描画サイズの拡大（1.4倍）と .venv 再構築
- 状態: 完了
- 内容:
  - `frontend/static/js/main.js`: `CONFIG.puyoScale: 1.4` を追加し、`paintCell` をセル中心基準の拡大描画へ変更。
    描画直径が 約28px（セル30px収まり）→ **約42px（1.4倍・隣セルへはみ出し）** になり、ぷよが大きく見える。
    フォールバック円（画像未ロード時）も同率で拡大。
  - `frontend/static/index.html`: NEXTプレビュー用 canvas を 60x30 → **72x42** に拡大（1.4倍描画のクリップ回避）。
  - **環境修復**: `.venv` が Python 3.9.7 で破損しているのを検出（uvicornのclickが3.10未満で起動不可）。
    Python 3.11.15 で作り直し `pip install -r requirements.txt` で復旧。
- 結果:
  - バックエンド: **74件成功 / カバレッジ91.58% / ruff通過**（再構築後の .venv で確認）
  - E2E: Playwright **13件成功**
  - 実機確認: サーバー起動→ぷよ画像6枚がプリロードされ、NEXT canvas で円直径約42px（1.4倍）の描画をピクセル検査で確認
- 残タスク: コンピュータAIの強化（連鎖考慮）・壁キック・ACTIVE_GAMES 永続化は従来どおり未対応。

### 13.1 ぷよ画像の差し替え（白灰バック除去・球が枠いっぱい表示）
- 状態: 完了
- 内容:
  - 原因調査: 旧画像は1408x768の**不透明な白灰バック（~240）**に球が小さく描かれており、
    円クリップ表示で「大きな薄い円＋中央の小さい球」に見えていた（球の占める割合 幅31〜40% / 高さ60〜70%）。
  - 対応: 6枚を**球の領域でトリミングして差し替え**（約440〜590 x 477〜537px）。球が枠をほぼ全体占める。
    `main.js` の描画ロジックは変更不要（既に画像を1.4倍セルで円クリップ描画している）。
- 結果:
  - ピクセル検証: NEXT canvas の円の縁（中心から約19px）が球の色（例 blue: rgb(102,191,226)）で、
    従来の白灰（~240）が写っておらず、球が枠いっぱいに表示されることを確認
  - E2E: Playwright **13件成功** / バックエンド **74件成功 / カバレッジ94.67% / ruff通過**
- 残タスク: コンピュータAIの強化（連鎖考慮）・壁キック・ACTIVE_GAMES 永続化は従来どおり未対応。

### 13.2 コンピュータAIの連鎖2手読みと形作り強化
- 状態: 完了
- 方針（ユーザー承認: 推奨案1+2 = 2手読み（ビーム幅8）＋ 形作り評価）:
  - 1手先評価のみで弱いため、NEXT組を読む2手読み（ミニマックス的ビーム探索）と、
    連鎖の種を作る形評価（段差・同色隣接・谷）を追加する。
- 実装:
  - `backend/app/game/ai.py`:
    - `choose_move(..., next_pair=None, beam_width=8)` を追加。`next_pair` 指定時、
      難易度4〜5のみ2手読みを行う（それ以外は従来の1手評価へフォールバック）。
      1手目上位をビーム幅（既定8）に絞り、各枝で2手目（next_pairの32手）を仮置きして
      将来最大連鎖 `chain2` を計測し、評価タプルへ加える。
    - `_lookahead_best_chain()`: 1手目を配置・連鎖解決した盤へ2手目を展開し最良連鎖を返す
      （コピー盤面のみ使用し非破壊）。
    - `_shape_score()`: 配置後の形状評価。段差（隣接列差2以上+2）、単調階段（+4）、
      谷（両隣より2以上低い+3）、同色隣接（1接続ごと-1加点＝連鎖の芽）。
    - `_build_score()` 拡張: 難易度4〜5は「連鎖→将来連鎖→おじゃま→形状→平坦」、
      3は「平坦→連鎖→形状」、1〜2は「平坦→連鎖→形状」の優先順位で比較。
    - `is_terminal_height()` を追加（上端一歩手前 rows-2 の判定）。
  - `backend/app/game/game.py`: `apply_computer_turn` で `computer_next_pairs(1)[0]` を
    `next_pair` として `choose_move` へ渡す（2手読みの供給）。
  - `backend/tests/test_ai.py`:
    - 追加6件: `test_lookahead_best_chain_detects_future_chain`（遠い列の3連結を次手で連鎖できることを2手読みが検出）
      / `test_choose_move_difficulty5_with_next_pair`（回帰）/ `test_build_score_difficulty4_prefers_future_chain`
      / `test_shape_score_rewards_same_color_adjacency` / `test_shape_score_penalizes_monotonic_staircase`
      / `test_is_terminal_height`。
- 結果:
  - バックエンド: **87件成功（新規6件）/ カバレッジ93.77% / ruff全通過**
  - E2E: Playwright **14件成功**（回帰なし・フロント無変更）
  - 性能: 2手読み1手あたり最悪約37.5ms（難易度5・40回計測）。CPU間隔700ms枠内に十分収まる。
  - 機能確認: `next_pair` 指定時に難易度5が2手読みで将来連鎖を考慮して手を選ぶこと、
    1〜3は平坦優先の従来挙動を維持（後方互換）。
- 残タスク: 壁キック・ACTIVE_GAMES 永続化は従来どおり未対応。2手先探索で十分強い（強化学習は対象外）。

### 14. コンピュータAIの配置改善（単列縦積みの解消・平坦度評価）
- 状態: 完了
- 方針（ユーザー承認: 「均等積みのみ」スコープ）:
  - 旧実装の不具合を調査し、原因を特定した上で `choose_move` を刷新する。
  - 原因1: `choose_move` は「最小高さの列（heights.index(min_h)）＋回転0固定」のみで、
    端列（col7）や横2個が入らない列を選んでも着地可否を確認しなかった。
  - 原因2: 着地できない時に呼ばれる `_find_safe_move` の「配置後の最上部が最も低い手」の
    実装が逆転しており（min(top) = 最上部が小さい = 高い列に載せる手）、結果として
    1列を満杯（高さ15）まで集中的に積む「単列縦積み」を繰り返していた。
  - 対策: 全列×全回転(0/90/180/270)の着地候補を列挙し、配置後の列高さのばらつき
    （max−min）が最小・最大高さが低い手を選ぶ平坦度評価へ書き換える。
- 実装:
  - `backend/app/game/ai.py`:
    - `_compute_landing(board, piece)`: game.py と同一アルゴリズムの着地計算を追加
      （AI評価とゲーム実装の食い違いによるフォールバック再発を防ぐ）。
    - `_resulting_heights(board, cells)`: 盤面コピーへ配置して配置後の各列高さを計算。
    - `choose_move(...)`: 全 (col, rotation) を試し配置可能な手だけを候補化。
      評価 = (spread, max_height+自滅ペナルティ, col) のタプル比較。
      上端一歩手前（rows-2）へ届く手はペナルティ100で不利化。
      満杯等で候補ゼロの場合は「最も低い列」を返す安全網を維持。
      難易度が低いほどベスト手の近傍（spread+2以内）からランダム選択。
    - `simulate_drop` は変更なし（後方互換・既存テスト維持）。
  - `backend/app/game/game.py`: `apply_computer_turn` の `choose_move` 呼び出しへ
    `landing=self._compute_landing` を渡し、AI評価と配置判定を完全一致させる。
    `_find_safe_move` は満杯時の安全網として残置（AIが有効手のみ返すため実質未使用）。
  - `backend/tests/test_ai.py`:
    - 不均等盤面 [2,2,2,2,2,1,1,0] で配置後の最大高さ≤3・ばらつき≤2を検証する
      単列縦積み防止の回帰テストを追加（旧実装では最大高さ4以上になり失敗する）。
    - 返す手が必ず着地可能であるテスト（30回・難易度1〜5）を追加。
    - 満杯盤面で範囲内の手を返す安全網テストを追加。
- 結果:
  - バックエンド: **77件成功 / カバレッジ92.27% / ruff全通過**
  - E2E: Playwright **13件成功**
  - 動作検証（難易度5・seed=7・160手シミュレーション）:
    - 旧実装: 単列縦積み（列0が 2→4→…→15 満杯、他列は1〜2のまま）。
    - 新実装: t=20→spread=1 / t=40→spread=1 / t=60→spread=1 / t=80→spread=1。
      全列が均等に上昇し、満杯到達時も max−min=1（単列縦積みが完全に消失）。
- 残タスク: 連鎖考慮AI（ロードマップ5）・壁キック・ACTIVE_GAMES 永続化は従来どおり未対応。

### 15. ぷよサイズ1.0x復帰とCONFIG集約リファクタ（手動調整しやすく）
- 状態: 完了
- 方針（ユーザー承認: 「E2E追加」「4分割コミット」）:
  - ぷよ描画倍率を 1.4x → **1.0x** へ戻す。
  - ぷよの見た目サイズを「1箇所（CONFIG.cellSize / CONFIG.puyoScale）」の手動変更だけで
    盤面canvas・NEXT枠・レイアウト全体へ波及するよう、ハードコードを排除してリファクタする。
- 実装:
  - `frontend/static/js/main.js`:
    - `CONFIG.puyoScale: 1.4 → 1.0`。`cellSize` / `puyoScale` を手動変更ポイントとする
      ガイドコメントを追加。`nextPreviewCount` / `boardGap` を追加。
    - CONFIG直後の自動導出ブロックを追加（手動変更不要）:
      `boardWidth = cols*cellSize` / `boardHeight = rows*cellSize` /
      `nextWidth = cellSize*(1+puyoScale)` / `nextHeight = cellSize*puyoScale`。
    - `applyCanvasSizes()` を新設し `init()` から呼び出し、6つのcanvasの width/height と
      `#game-screen.style.maxWidth`（boardWidth*2 + boardGap + 32）を一元設定。
  - `frontend/static/index.html`: 6つのcanvasについていた width/height 属性を除去
    （JS導出へ一本化し、直書きのパラメータ重複を排除）。
  - `frontend/static/css/style.css`: `#game-screen max-width:620px` はフォールバック値とし、
    JSが内側styleで優先上書きする旨をコメント化。
  - `frontend/tests/example.spec.js`: 「canvasサイズがCONFIG導出値と一致する」E2Eテストを追加
    （盤面 240x450 / NEXT 60x30 / max-width 536px、いずれも scale=1.0 での導出値）。
- 結果:
  - E2E: Playwright **14件成功**（新規1件含む）
  - バックエンド: **77件成功 / カバレッジ92.27%**（無変更・回帰なし）/ ruff通過
  - 実機確認: ぷよがセルぴったりの 1.0x 表示、NEXT枠が 60x30 に戻る
- 残タスク: 連鎖考慮AI（ロードマップ5）・壁キック・ACTIVE_GAMES 永続化は従来どおり未対応。

### 16. スタート画面のハイスコア一覧にプレイヤー名を表示
- 状態: 完了
- 方針（ユーザー承認: バックエンドJOIN／「名前 / 難易度 / 点数」形式）:
  - ハイスコアの一覧が user_id のみで名前が無いため、表示で誰の記録か分からない問題を解消する。
  - scores と users をJOINしてプレイヤー名をAPI応答へ含め、フロントは1リクエストで表示する。
- 実装:
  - `backend/app/schemas.py`: `ScoreResponse` に `player_name: str = ""` を追加
    （create_score 等の `from_attributes` 経路では ORMに属性が無いため空文字が適用され既存動作を維持）。
  - `backend/app/api/scores.py`: `list_scores()` で `User` をJOIN
    （`query.add_entity(User.name).join(...)`）し、`player_name=user.name` を設定してレスポンス構築。
  - `backend/tests/test_scores.py`: 新設。一覧APIが `player_name` を返すこと・作成レスポンスが
    空文字フォールバックであること・`utest_` プレフィックス＋scores/users削除で冪等なことを検証。
  - `frontend/static/js/main.js` `loadHighScores()`: 表示を
    `1位: たろう / 難易度3 / 120点 (win)` へ変更（`player_name` 空なら `名無し`）。
- 結果:
  - バックエンド: **79件成功（新規2件）/ カバレッジ94.02% / ruff全通過**
  - E2E: Playwright **14件成功**
  - 実機API確認: `GET /api/scores` の応答に `player_name`（users.name）が含まれること、
    作成レスポンスは `player_name: ""` になることを TestClient で確認
- 残タスク: 連鎖考慮AI（ロードマップ5）・壁キック・ACTIVE_GAMES 永続化は従来どおり未対応。

### 17. ぷよ描画の1.3x化と縦横比保持（潰れ補正）
- 状態: 完了
- 方針（ユーザー決定: 1.3x ／ 球の潰れは補正）:
  - 1.0x 復帰後に「画像内のぷよの割合が小さくなった」と報告があり、ピクセル検査で
    画像に余白が無いこと（不透明率100%）、見た目の縮小（直径42→30px）は1.0x化の
    直接の効果であることを確認。1.0よりも少し大きく（1.3x）へ変更する。
  - 既知の軽微事項である「非正方形画像（例 red 445x535）の正方形押し込みによる球の
    潰れ」を補正する。
- 実装:
  - `frontend/static/js/main.js`:
    - `CONFIG.puyoScale: 1.0 → 1.3`。導出値は NEXT枠 69x39（=ceil(30×2.3) × ceil(30×1.3)）、
      盤面 240x450 / max-width 536px は不変。
    - `paintCell()`: `drawImage` で非正方形ソースを正方形へ押し込むのをやめ、
      `target / max(iw, ih)` の等比縮尺（contain）で中央に描画し、球を潰さない。
    - `drawPairPreview()`: 枠の左・上を球が切れないよう `pad = radius - cell/2` だけ
      `ctx.translate` して中央寄せ描画。1.0x時（pad=0）は従来どおり動作。
  - `frontend/tests/example.spec.js`: NEXT canvas の期待値を 1.3x 導出の 69x39 へ更新
    （盤面 240x450・max-width 536px は不変）。
- 結果:
  - E2E: Playwright **14件成功**（canvasサイズ検証を 69x39 へ更新）
  - バックエンド: **79件成功 / カバレッジ94.02%**（無変更・回帰なし）/ ruff通過
  - 実機確認: ぷよが直径約39px（1.3x）で描画され、非正方形画像でも球の形が保たれる
- 残タスク: 連鎖考慮AI（ロードマップ5）・壁キック・ACTIVE_GAMES 永続化は従来どおり未対応。

### 18. コンピュータAIの連鎖考慮（ロードマップ5/連鎖予測）
- 状態: 完了
- 方針:
  - `choose_move` を「平坦度のみ」から「連鎖考慮」へ拡張する。
    全列×全回転の着地候補へ2色組を仮置きし、`resolve_chain` で連鎖を解決した結果
    （連鎖数・おじゃま・配置後の列高さ・連結芽）を評価して手を選ぶ。
  - 平坦度（単列縦積み防止）は維持し、難易度別に評価の優先順位を変える。
- 実装:
  - `backend/app/game/ai.py`:
    - `choose_move(..., color2=None)` を追加（未指定時は color と同色で後方互換）。
    - `_evaluate_placement`: 盤面コピーへ2色組を配置→`resolve_chain`→
      最大連鎖数・総おじゃま・配置後の列高さ・連結芽スコアを算出。
    - `_connection_potential`: 連鎖後の2〜3連結の同色グループ数から次の連鎖の芽を点数化
      （2連結+1 / 3連結+2）。大きいグループは消去済みのため残存しない。
    - `_build_score`: 難易度別に評価タプルを組立
      （難易度4〜5: 連鎖→おじゃま→平坦 / 3: 平坦→連鎖→おじゃま / 1〜2: 平坦→連鎖）。
    - 自滅ペナルティ（上端一歩手前 rows-2 で+100）と低難易度の近傍ランダム選択（spread+2）は維持。
  - `backend/app/game/game.py`: `apply_computer_turn` の `choose_move` へ `color2=secondary` を渡す。
  - `backend/tests/test_ai.py`:
    - 既存の不均等盤面テストを「実盤面を模し横方向に4連結しない配置」へ修正
      （連鎖解決で既存の4連結が消え、平坦度検証が崩れるのを防ぐ）。
    - 追加: 連鎖を作れる手を難易度5が選ぶ検証 / 2個目の色（color2）の有無で
      連鎖可否が変わる手を選ぶ検証。
  - `backend/tests/test_scores.py`: テスト分離の脆弱性を解消（一覧の limit=10 から
    新規スコアが溢れるのを防ぐため、確実に上位へ入る高スコアを使用）。
- 結果:
  - バックエンド: **81件成功 / カバレッジ93.54% / ruff全通過**
  - E2E: Playwright **14件成功**（回帰なし）
- 残タスク: 壁キック・ACTIVE_GAMES 永続化は従来どおり未対応。2手先探索は対象外。

---

## Gitコミット履歴（最新42件）
```
e5497bd docs: ハンドオーバーメモ更新（フェーズ17: ぷよ1.3x化と潰れ補正）
f4cfaec test: NEXT canvasサイズ期待値を1.3x導出（69x39）へ更新
94c41c1 feat: ぷよ描画を1.3xへ変更し縦横比を保持（潰れ補正・NEXT枠収め調整）
61b2ea3 docs: ハンドオーバーメモ更新（フェーズ16: ハイスコアへプレイヤー名表示）
29d51c2 feat: スタート画面のハイスコア一覧にプレイヤー名を表示
6f8564d feat: ハイスコアAPIにプレイヤー名をJOINで返却（ScoreResponse.player_name）
db65b2b docs: ハンドオーバーメモ更新（フェーズ15: ぷよサイズ1.0xとCONFIG集約）
d94ef65 test: canvasサイズがCONFIG導出値に一致するE2E検証を追加
4661120 chore: puyoScaleを1.4→1.0へ変更（基本サイズに戻す）
2f9ea17 feat: ぷよサイズをCONFIGへ集約しCanvas・NEXT枠・レイアウトを自動導出
7702258 docs: ハンドオーバーメモ更新（フェーズ14: CPU配置改善）
4633d25 test: CPU単列積み防止・着地保証の回帰テスト追加
7785acb feat: CPUの単列縦積みを防止（平坦度評価の手選択へ刷新）
6ff4f6c chore: ぷよ画像を球全体が枠を占める形に差し替え（白灰バック除去）
914f358 feat: ぷよ描画を1.4倍化（puyoScale）しNEXTプレビュー枠を拡大
e881703 feat: 6色化（purple追加）と盤面8列x15行への拡張
ccb98d5 test: 6色消去計上・盤面サイズ変更に伴うテスト整備
40734ba feat: ぷよ画像6枚を追加（red/yellow/blue/green/purple/garbage.png）
d88b4b8 test: CPUポーリングのE2Eテスト追加（モックAPI）
28594a5 feat: フロントNEXT表示とCPUポーリング再生（1手ずつFIFO再生・over後の結果表示）
111bf77 test: CPU同時進行のバックエンドテスト追加（カーソル分離・after_seq・140秒draw）
a6293ae feat: ルートを静的ファイル配信へ変更（/css /js index.html）
93f2c9a feat: CPU同時進行（共有色キュー分離・サーバ内蔵クロック・after_seq 取得・140秒draw）
cb7e7af docs: コンピュータ動作問題の記録と誤字修正、Gitコミット履歴更新
997f462 docs: MITライセンス追加とREADMEのライセンス更新
8857485 docs: ギャップ分析の詳細をハンドオーバーに追記
8be1ca8 docs: ぷよぷよエンジン機能調査結果を記録
565db58 docs: ハンドオーバーメモ更新（フロント演出フェーズ完了）
213e2a4 test: 勝敗表現・ループUIのE2Eテスト追加
be94305 feat: 勝敗表現・スタート画面ループ・コンピュータ盤面描画・スコア自動保存
9f04319 docs: ハンドオーバーメモ更新（勝敗判定フェーズ完了）
4ad181e test: 勝敗判定のテスト追加（おじゃ配信・死亡優先）
2714b66 feat: 勝敗判定の本実装（おじゃ配信・均等配分・死亡優先）
0bbeaf1 docs: ハンドオーバーメモ更新（ロードマップ4完了）
8d01664 feat: フロント自動落下・キーボード操作・2個組ピース
afdf62e feat: 2個組ピース配置（バックエンド）
ed046a1 docs: ハンドオーバーメモ追加とAGENTS.md定常ルール追記
5a7440b test: バックエンドテストとカバレッジ整備
86d052d feat: フロントエンド（スタート画面・ゲーム画面）
4814108 feat: ゲーム・ユーザー・スコアAPI
48eae31 feat: ゲームロジックとアプリ基盤
3847840 chore: プロジェクト骨格
```

---

## 残タスク（ロードマップ）
- [x] 4. ゲーム進行の本実装（自動落下・キーボード/操作での実対戦）
- [x] 5. コンピュータAIの強化（連鎖予測）
- [x] 6. 勝敗判定の本実装（配信のおじゃま等）
- [x] 7. 勝敗演出（アニメーション）
- [x] 8. スタート画面へ戻るループ
- [x] ゲーム終了時の scores 自動保存（user 連動）
- [ ] ACTIVE_GAMES の永続化（インメモリのため）
- [x] コンピュータ盤面の描画反映（現在は空盤面表示）
- [x] コンピュータの落下アニメーションを見える化（残タスク: ロードマップ5/AI強化の前提）
- [x] コンピュータAIの配置改善（単列縦積み解消・平坦度評価）
- [x] ぷよサイズのCONFIG集約（1.0x復帰・canvas/NEXT枠を自動導出）
- [x] ハイスコア一覧へのプレイヤー名表示（scores×users JOIN）
- [x] ぷよ描画の1.3x化と縦横比保持（潰れ補正）
- [x] コンピュータAIの強化（連鎖考慮）（残タスク: ロードマップ5）
- [x] コンピュータAIの連鎖2手読み（ビーム幅8）と形作り評価（段差・同色隣接・谷）
- [x] 定期手と交互進行感の演出
- [x] NEXTぷよ実装（次ぷよプレビュー・ぷよキュー×2）
- [x] ぷよ組の2色化（ギャップ対応）
- [x] CPU NEXT 表示・CPU 2個組落下（ギャップ対応・共有色キュー化）
- [ ] 壁キック（ギャップ対応可否を調整）※分裂着地はクローズ済み（剛体同時着地を維持）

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
- 関数は単一責務・型ヒント・docstring・file header（AGENTS.md規約準拠）