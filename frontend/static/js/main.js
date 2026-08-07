/*
 * main.js
 * Purpose : フロントエンドの起動・ゲーム進行を管理する（Why）
 * Spec     : スタート画面の操作、ゲームAPI連携、盤面描画を提供する（What）
 * Assumption: バックエンドAPIは同一オリジン /api で利用する（Assumption）
 * I/O      : バックエンドAPIと対話し、Canvasへ描画する（I/O）
 * Caution  : ぷよの自動落下は行わず、ボタン操作で配置する簡易版（Caution）
 * FutureWork: 自動落下・連鎖演出・おじゃま描画を追加（Future Work）
 * ChangeLog: 2026-08-07 初版作成（Change Log）
 */

// 設定値：盤面・セルの大きさ・色
const CONFIG = {
  rows: 13,
  cols: 6,
  visibleRows: 12,
  cellSize: 30,
  colors: ["#ff4081", "#ffd740", "#40c4ff", "#69f0ae"], // ぷよの色
  garbage: "#9e9e9e",
};

// アプリ状態
const state = {
  gameId: null,
  playerName: "",
  difficulty: 3,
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

/** ゲームを開始し、状態を保存する */
async function startGame() {
  const nameInput = $("player-name");
  const name = (nameInput && nameInput.value.trim()) || "ゲスト";
  state.playerName = name;
  state.difficulty = parseInt($("difficulty").value, 10);

  try {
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
    showScreen("game-screen");
    draw(game);
    $("game-status").textContent = "対戦中";
  } catch (err) {
    console.error("ゲーム開始失敗", err);
    alert("ゲームを開始できませんでした");
  }
}

/** ゲーム画面へ一手を送る */
async function placePuyo(col, color) {
  if (state.gameId == null) {
    return;
  }
  try {
    const resp = await fetch(`/api/game/${state.gameId}/move`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ col, color: color || 0 }),
    });
    if (!resp.ok) {
      throw new Error(`HTTP ${resp.status}`);
    }
    const game = await resp.json();
    draw(game);
    if (game.over) {
      $("game-status").textContent = `結果: ${resultLabel(game.result)}`;
    }
  } catch (err) {
    console.error("手の送信に失敗", err);
  }
}

/** 勝敗結果を日本語表記へ変換する */
function resultLabel(result) {
  if (result === "win") return "勝利！";
  if (result === "lose") return "敗北…";
  if (result === "draw") return "引き分け";
  return "不明";
}

/** Canvasへ2つの盤面を描画する */
function draw(game) {
  drawBoard("player-canvas", game.player_board);
  drawBoard("computer-canvas", game.computer_board);
  $("score-display").textContent = `スコア: ${game.player_score}`;
}

/** 1つのボードをCanvasへ描画する */
function drawBoard(id, board) {
  const canvas = $(id);
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  const cell = CONFIG.cellSize;

  for (let r = 0; r < CONFIG.rows; r++) {
    for (let c = 0; c < CONFIG.cols; c++) {
      const value = board && board[r] ? board[r][c] : null;
      const x = c * cell;
      const y = r * cell;
      if (value !== null && value !== undefined) {
        ctx.fillStyle = value < 0 ? CONFIG.garbage : CONFIG.colors[value] || "#fff";
        ctx.beginPath();
        ctx.arc(x + cell / 2, y + cell / 2, cell / 2 - 3, 0, 2 * Math.PI);
        ctx.fill();
      }
    }
  }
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
  $("back-btn").addEventListener("click", () => {
    showScreen("start-screen");
    loadHighScores();
  });
  $("move-left").addEventListener("click", () => placePuyo(0, 0));
  $("move-right").addEventListener("click", () => placePuyo(5, 0));
  $("drop-btn").addEventListener("click", () => placePuyo(2, 0));
}

document.addEventListener("DOMContentLoaded", init);