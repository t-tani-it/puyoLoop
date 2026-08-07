/*
 * main.js
 * Purpose : フロントエンドの起動・ゲーム進行を管理する（Why）
 * Spec     : 2個組ピースの自動落下・キーボード操作・当たり判定・API連携・描画を提供する（What）
 * Assumption: バックエンドAPIは同一オリジン /api で利用する（Assumption）
 * I/O      : バックエンドAPIと対話し、Canvasへ描画する（I/O）
 * Caution  : 落下中ピースはクライアント側で制御し、ロック時のみサーバへ送信する（Caution）
 * FutureWork: 連鎖演出・おじゃま描画・スタート画面ループ（Future Work）
 * ChangeLog: 2026-08-07 初版作成（Change Log）
 *            2026-08-07 自動落下・キーボード操作・2個組ピースを追加（Change Log）
 *            2026-08-07 コンピュータ盤面描画・スコア自動保存・結果演出・再開を追加（Change Log）
 */

// 設定値：盤面・セルの大きさ・色・落下速度
const CONFIG = {
  rows: 13,
  cols: 6,
  cellSize: 30,
  colors: ["#ff4081", "#ffd740", "#40c4ff", "#69f0ae"], // ぷよの色（0〜3）
  garbage: "#9e9e9e",
  fallIntervalMs: 450, // 自動落下の間隔（ミリ秒）
};

// 2個組ピースの回転別オフセット（サーバ Piece と同一仕様）
// 基点(row=0,col=0)を列 col に置いたときの2セル座標
function pieceOffsets(rotation) {
  const rot = ((rotation % 360) + 360) % 360;
  if (rot === 0) return [[0, 0], [0, 1]];
  if (rot === 90) return [[0, 0], [1, 0]];
  if (rot === 180) return [[0, 0], [0, -1]];
  return [[0, 0], [-1, 0]]; // 270
}

// アプリ状態
const state = {
  gameId: null,
  userId: null,
  playerName: "",
  difficulty: 3,
  board: [], // サーバから受け取る固定盤面（player）
  computerBoard: [], // サーバから受け取るコンピュータ盤面
  score: 0, // プレイヤーの得点
  piece: null, // 落下中ピース {row, col, rotation, color}
  falling: false, // 落下中か（API送信の排他制御）
  lock: false,
  over: false,
  result: null,
  dropTimer: null,
};

/** 要素を取得するヘルパー */
function $(id) {
  return document.getElementById(id);
}

/** ハイスコアをAPIから取得しリストへ描画する */
async function loadHighScores() {
  const list = $("highscore-list");
  try {
    const resp = await fetch("/api/scores?limit=5");
    if (!resp.ok) {
      throw new Error(`HTTP ${resp.status}`);
    }
    const scores = await resp.json();
    if (!Array.isArray(scores) || scores.length === 0) {
      list.innerHTML = "<li>まだ記録がありません</li>";
      return;
    }
    list.innerHTML = scores
      .map(
        (s, i) =>
          `<li>${i + 1}位: 難易度${s.difficulty} / ${s.score}点 (${s.result})</li>`
      )
      .join("");
  } catch (err) {
    console.error("ハイスコア取得失敗", err);
    list.innerHTML = "<li>読み込みに失敗しました</li>";
  }
}

/** ユーザーが存在すればIDを取得、なければ作成する */
async function ensureUser(name) {
  const usersResp = await fetch("/api/users");
  const users = await usersResp.json();
  const found = (users || []).filter((u) => u.name === name);
  if (found.length > 0) {
    return found[0].id;
  }
  const createResp = await fetch("/api/users", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name }),
  });
  const created = await createResp.json();
  return created.id;
}

/** ゲームを開始し、初期盤面と最初のピースを生成する */
async function startGame() {
  const nameInput = $("player-name");
  const name = (nameInput && nameInput.value.trim()) || "ゲスト";
  state.playerName = name;
  state.difficulty = parseInt($("difficulty").value, 10);

  try {
    // プレイヤー（user）を取得し、終了時のスコア保存に user_id を保持する
    state.userId = await ensureUser(name);
    const resp = await fetch("/api/game/start", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ difficulty: state.difficulty }),
    });
    if (!resp.ok) {
      throw new Error(`HTTP ${resp.status}`);
    }
    const game = await resp.json();
    state.gameId = game.game_id;
    state.board = game.player_board;
    state.computerBoard = game.computer_board;
    state.score = game.player_score;
    state.lock = false;
    state.over = false;
    state.result = null;
    showScreen("game-screen");
    spawnPiece();
    startAutoDrop();
    render();
    $("game-status").textContent = "対戦中";
  } catch (err) {
    console.error("ゲーム開始失敗", err);
    alert("ゲームを開始できませんでした");
  }
}

/** 新しいピースを生成する（色は0〜3からランダム供給） */
function spawnPiece() {
  const color = Math.floor(Math.random() * CONFIG.colors.length);
  state.piece = { row: -1, col: Math.floor(CONFIG.cols / 2), rotation: 0, color };
}

/** ピースの現在セル座標リストを返す */
function pieceCells(piece) {
  return pieceOffsets(piece.rotation).map(([dr, dc]) => [
    piece.row + dr,
    piece.col + dc,
  ]);
}

/** セルが盤面内かつ空かを判定する（board は固定盤面） */
function isFree(row, col) {
  if (row < 0) return true; // 盤面上方は空扱い
  if (row >= CONFIG.rows || col < 0 || col >= CONFIG.cols) return false;
  return state.board[row][col] == null;
}

/** ピース全体が移動先で成立するかを判定する */
function canPlace(piece) {
  return pieceCells(piece).every(([r, c]) => isFree(r, c));
}

/** 落下を1段試行する。落下できたら true */
function tryFallDigit() {
  const p = state.piece;
  if (!p) return false;
  const next = { ...p, row: p.row + 1 };
  if (canPlace(next)) {
    state.piece = next;
    return true;
  }
  return false;
}

/** 自動落下のタイマーを開始する */
function startAutoDrop() {
  stopAutoDrop();
  state.dropTimer = setInterval(() => {
    if (state.over || !state.piece || state.lock) return;
    if (!tryFallDigit()) {
      lockPiece();
    } else {
      render();
    }
  }, CONFIG.fallIntervalMs);
}

function stopAutoDrop() {
  if (state.dropTimer) {
    clearInterval(state.dropTimer);
    state.dropTimer = null;
  }
}

/** ピースをロック（着地）し、サーバへ一手を送信する */
async function lockPiece() {
  if (!state.piece || state.lock || state.over) return;
  state.lock = true;
  const piece = state.piece;
  state.piece = null;
  try {
    const resp = await fetch(`/api/game/${state.gameId}/move`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        col: piece.col,
        rotation: piece.rotation,
        color: piece.color,
      }),
    });
    if (!resp.ok) {
      throw new Error(`HTTP ${resp.status}`);
    }
    const game = await resp.json();
    state.board = game.player_board;
    state.computerBoard = game.computer_board;
    state.score = game.player_score;
    state.lock = false;
    render();
    if (game.over) {
      state.over = true;
      state.result = game.result;
      stopAutoDrop();
      $("game-status").textContent = `結果: ${resultLabel(game.result)}`;
      saveScore(game.result);
      showResult(game.result);
      return;
    }
    spawnPiece();
    render();
  } catch (err) {
    console.error("手の送信に失敗", err);
    state.lock = false;
  }
}

/** 左/右へ1列移動する */
function movePiece(dx) {
  if (!state.piece || state.lock || state.over) return;
  const next = { ...state.piece, col: state.piece.col + dx };
  if (canPlace(next)) {
    state.piece = next;
    render();
  }
}

/** 時計回りに回転する */
function rotatePiece() {
  if (!state.piece || state.lock || state.over) return;
  const next = { ...state.piece, rotation: (state.piece.rotation + 90) % 360 };
  if (canPlace(next)) {
    state.piece = next;
    render();
  }
}

/** ソフトドロップ（1行下げる） */
function softDrop() {
  if (!state.piece || state.lock || state.over) return;
  if (!tryFallDigit()) {
    lockPiece();
  }
  render();
}

/** ハードドロップ（最下部まで即落下しロック） */
function hardDrop() {
  if (!state.piece || state.lock || state.over) return;
  while (tryFallDigit()) {
    // 最下部まで落下
  }
  render();
  lockPiece();
}

/** 勝敗結果を日本語表記へ変換する */
function resultLabel(result) {
  if (result === "win") return "勝利！";
  if (result === "lose") return "敗北…";
  if (result === "draw") return "引き分け";
  return "不明";
}

/** キーボード入力のハンドラ */
function onKeyDown(e) {
  if (!state.gameId || $("game-screen").classList.contains("hidden")) return;
  // 入力欄フォーカス中は無視
  const tag = document.activeElement && document.activeElement.tagName;
  if (tag === "INPUT" || tag === "SELECT") return;

  switch (e.key) {
    case "ArrowLeft":
      e.preventDefault();
      movePiece(-1);
      break;
    case "ArrowRight":
      e.preventDefault();
      movePiece(1);
      break;
    case "ArrowUp":
      e.preventDefault();
      rotatePiece();
      break;
    case "ArrowDown":
      e.preventDefault();
      softDrop();
      break;
    case " ":
    case "Spacebar":
      e.preventDefault();
      hardDrop();
      break;
  }
}

/** Canvasへ2つの盤面を描画し、落下中ピースを重ねる */
function render() {
  drawBoard("player-canvas", state.board, true);
  drawBoard("computer-canvas", state.computerBoard, false);
  const scoreEl = $("score-display");
  if (scoreEl) {
    scoreEl.textContent = `スコア: ${state.score}`;
  }
}

/** 勝敗結果をオーバーレイ（結果演出）で表示する */
function showResult(result) {
  const overlay = $("result-overlay");
  const label = $("result-label");
  const score = $("result-score");
  label.textContent = resultLabel(result);
  label.className = `result-label ${result}`;
  score.textContent = `スコア: ${state.score} 点 / 難易度: ${state.difficulty}`;
  overlay.classList.remove("hidden");
}

/** ゲーム終了時にハイスコアへ自動保存する */
async function saveScore(result) {
  if (!state.userId) return;
  try {
    await fetch("/api/scores", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        user_id: state.userId,
        difficulty: state.difficulty,
        score: state.score,
        result,
      }),
    });
  } catch (err) {
    console.error("スコア保存に失敗", err);
  }
}

/** ゲーム画面からスタート画面へ戻る（ループ） */
function returnToStart() {
  stopAutoDrop();
  $("result-overlay").classList.add("hidden");
  state.piece = null;
  showScreen("start-screen");
  loadHighScores();
}

/** 同じ設定でゲームを再開する */
function restartGame() {
  $("result-overlay").classList.add("hidden");
  startGame();
}

/** 1つのボードをCanvasへ描画する（落下中ピースを player に重ねる） */
function drawBoard(canvasId, board, showPiece) {
  const canvas = $(canvasId);
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  const cell = CONFIG.cellSize;

  for (let r = 0; r < CONFIG.rows; r++) {
    for (let c = 0; c < CONFIG.cols; c++) {
      const value = board && board[r] ? board[r][c] : null;
      if (value != null) {
        const color = value < 0 ? CONFIG.garbage : CONFIG.colors[value] || "#fff";
        paintCell(ctx, c, r, cell, color);
      }
    }
  }

  if (showPiece && state.piece) {
    pieceCells(state.piece).forEach(([r, c]) => {
      if (c >= 0 && c < CONFIG.cols) {
        paintCell(ctx, c, r, cell, CONFIG.colors[state.piece.color]);
      }
    });
  }
}

/** セル（ぷよ）を1個描画する */
function paintCell(ctx, c, r, cell, color) {
  ctx.beginPath();
  ctx.arc(c * cell + cell / 2, r * cell + cell / 2, cell / 2 - 3, 0, 2 * Math.PI);
  ctx.fillStyle = color;
  ctx.fill();
}

/** 画面を切り替える */
function showScreen(id) {
  $("start-screen").classList.add("hidden");
  $("game-screen").classList.add("hidden");
  $(id).classList.remove("hidden");
}

/** 初期化処理 */
function init() {
  loadHighScores();
  $("start-btn").addEventListener("click", startGame);
  $("back-btn").addEventListener("click", returnToStart);
  $("restart-btn").addEventListener("click", restartGame);
  $("to-start-btn").addEventListener("click", returnToStart);
  $("move-left").addEventListener("click", () => movePiece(-1));
  $("move-right").addEventListener("click", () => movePiece(1));
  $("rotate-btn").addEventListener("click", rotatePiece);
  $("softdrop-btn").addEventListener("click", softDrop);
  $("drop-btn").addEventListener("click", hardDrop);
  document.addEventListener("keydown", onKeyDown);
}

document.addEventListener("DOMContentLoaded", init);