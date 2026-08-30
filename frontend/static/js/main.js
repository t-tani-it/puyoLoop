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
 *            2026-08-07 コンピュータの落下アニメーションを追加（Change Log）
 *            2026-08-07 2個別色ピースとNEXTぷよプレビュー（2組）を追加（Change Log）
 *            2026-08-08 共有色キュー対応：サーバから組を供給し、CPU NEXTを表示（Change Log）
 *            2026-08-08 ぷよ画像描画（drawImage）・6色化（purple追加）・盤面を8列x15行へ拡張（Change Log）
 *            2026-08-08 ぷよ描画を1.4倍化（puyoScale）・NEXT枠を拡大（Change Log）
 *            2026-08-10 ぷよサイズをCONFIGへ集約しcanvas・NEXT枠・レイアウトを自動導出（1.0xへ戻す）（Change Log）
 *            2026-08-10 ハイスコア一覧にプレイヤー名を表示（Change Log）
 *            2026-08-10 ぷよ描画を1.3xへ変更し、縦横比を保持（潰れ補正）・NEXT枠の収まり調整（Change Log）
 *            2026-08-10 ぷよ画像の描画をcontain→coverへ変更し、丸い枠いっぱいに表示（Change Log）
 *            2026-08-10 レイアウト3列化: NEXTプレビューを中央エリアへ集約、左右へおじゃま表示エリア（枠のみ）を追加（Change Log）
 */

// 設定値：盤面・セルの大きさ・色・落下速度・ぷよ画像パス
// ★ぷよの見た目の大きさは cellSize と puyoScale の2項目を手動で変更する。
//   以下の canvas サイズ・NEXT枠・レイアウトは applyCanvasSizes() が自動導出するため、
//   他の場所は変更する必要はない。
const CONFIG = {
  rows: 15,
  cols: 8,
  cellSize: 30, // セル（ます）1個のpx。大きくすると盤面・NEXTが縦横に広がる
  puyoScale: 1.3, // ぷよの描画倍率（1.0=セルぴったり。1.3等にすると隣セルへはみ出して大きく見える）
  colors: ["#ff4081", "#ffd740", "#40c4ff", "#69f0ae", "#b388ff"], // ぷよの色（0〜4）
  garbage: "#9e9e9e",
  fallIntervalMs: 450, // 自動落下の間隔（ミリ秒）
  cpuPollMs: 200, // CPU進行を取得するポーリング間隔（ミリ秒）
  nextPreviewCount: 2, // NEXTプレビューの表示組数
  boardGap: 24, // 盤面2枚の間隔（px）。#game-screen の最大幅の自動設定に使う
  // ぷよの画像パス（static/img/puyo/ に用意する。色は5種＋おじゃ計6枚）
  // 画像が無い・読めない場合は円描画（paintCell）へフォールバックする
  puyoImages: {
    0: "/img/puyo/red.png",
    1: "/img/puyo/yellow.png",
    2: "/img/puyo/blue.png",
    3: "/img/puyo/green.png",
    4: "/img/puyo/purple.png",
    garbage: "/img/puyo/garbage.png",
  },
};

// ---- 以下は上記CONFIGから自動導出する値（手動変更不要） ----
// 盤面1枚のcanvasサイズ（px）
CONFIG.boardWidth = CONFIG.cols * CONFIG.cellSize;
CONFIG.boardHeight = CONFIG.rows * CONFIG.cellSize;
// NEXTプレビュー1組のcanvasサイズ（px）。
// 幅: 2個横並び＋スケール分のはみ出し（cellSize*(1+puyoScale)）、高さ: 1個分の直径（cellSize*puyoScale）
CONFIG.nextWidth = Math.ceil(CONFIG.cellSize * (1 + CONFIG.puyoScale));
CONFIG.nextHeight = Math.ceil(CONFIG.cellSize * CONFIG.puyoScale);

// プリロード済みのぷよ画像キャッシュ（key は puyoImages のキー）
const puyoImgCache = {};

/** ぷよ画像をプリロードする（読めない画像はスキップされ円描画フォールバック） */
function preloadPuyoImages() {
  Object.entries(CONFIG.puyoImages).forEach(([key, src]) => {
    if (puyoImgCache[key]) return;
    const img = new Image();
    img.onload = () => {
      puyoImgCache[key] = img;
      if (state.gameId) render(); // ゲーム中なら再描画して画像を反映
    };
    img.src = src;
  });
}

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
  piece: null, // 落下中ピース {row, col, rotation, color, color2}
  currentPair: null, // サーバから供給される現在の組 {color, color2}
  nextPieces: [], // プレイヤーのNEXTぷよプレビュー（サーバ供給）[{color, color2}, ...]
  computerNextPieces: [], // コンピュータのNEXTぷよプレビュー [{color, color2}, ...]
  falling: false, // 落下中か（API送信の排他制御）
  lock: false,
  over: false,
  result: null,
  dropTimer: null,
  // コンピュータの落下アニメーション制御用
  computerAnimFrame: null, // requestAnimationFrame のID
  computerAnimating: false, // アニメーション実行中フラグ
  // ポーリングによるCPU進行の制御用
  cpuPollTimer: null, // setInterval のID
  lastComputerSeq: 0, // クライアントが最後に受領したCPU手の seq（ACK用）
  computerMoveQueue: [], // 未再生のCPU手（1手ずつ再生するFIFO）
  computerPlaying: false, // CPU手の再生ループ実行中フラグ
  computerScore: 0, // コンピュータのスコア
  pendingResult: null, // CPU手の再生完了後に表示する終了結果（未再生時保持）
};

/** 要素を取得するヘルパー */
function $(id) {
  return document.getElementById(id);
}

/**
 * 全canvasの描画サイズと #game-screen の最大幅を CONFIG から導出して適用する。
 *
 * index.html 側でサイズを直書きせず、ここで一元設定することで
 * CONFIG.cellSize / CONFIG.puyoScale の手動変更が canvas・NEXT枠・レイアウトへ
 * 自動で波及する。
 *
 * Side Effects: window 上の canvas の width/height 属性と #game-screen の
 *   style.maxWidth を変更する。
 */
function applyCanvasSizes() {
  $("player-canvas").width = CONFIG.boardWidth;
  $("player-canvas").height = CONFIG.boardHeight;
  $("computer-canvas").width = CONFIG.boardWidth;
  $("computer-canvas").height = CONFIG.boardHeight;
  for (let i = 1; i <= CONFIG.nextPreviewCount; i += 1) {
    $(`next-canvas-${i}`).width = CONFIG.nextWidth;
    $(`next-canvas-${i}`).height = CONFIG.nextHeight;
    $(`next-canvas-c${i}`).width = CONFIG.nextWidth;
    $(`next-canvas-c${i}`).height = CONFIG.nextHeight;
  }
  // 中央NEXTエリアの幅を盤面幅に揃える（cellSize変更時も追随する）
  $("next-area").style.width = `${CONFIG.boardWidth}px`;
  // 盤面2枚＋中央NEXTエリア＋間隔2つ＋余白を収める最大幅（盤面サイズ変更時も追随する）
  const maxWidth = CONFIG.boardWidth * 3 + CONFIG.boardGap * 2 + 32;
  $("game-screen").style.maxWidth = `${maxWidth}px`;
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
          `<li>${i + 1}位: ${
            s.player_name || "名無し"
          } / 難易度${s.difficulty} / ${s.score}点 (${s.result})</li>`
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
    state.computerScore = game.computer_score;
    // サーバの共有色キューから現在の組とNEXT組を取得する
    state.currentPair = game.player_piece || randomPair();
    state.nextPieces = game.player_next || [];
    state.computerNextPieces = game.computer_next || [];
    state.lock = false;
    state.over = false;
    state.result = null;
    // CPU進行用の状態をリセットし、ポーリングを開始する
    state.lastComputerSeq = 0;
    state.computerMoveQueue = [];
    state.computerPlaying = false;
    showScreen("game-screen");
    spawnPiece();
    startAutoDrop();
    startCpuPolling();
    render();
    $("game-status").textContent = "対戦中";
  } catch (err) {
    console.error("ゲーム開始失敗", err);
    alert("ゲームを開始できませんでした");
  }
}

/** 新しい2個組ピース（2色）をランダム生成する（サーバ未供給時のフォールバック） */
function randomPair() {
  return {
    color: Math.floor(Math.random() * CONFIG.colors.length),
    color2: Math.floor(Math.random() * CONFIG.colors.length),
  };
}

/** 新しいピースを生成する（サーバから供給された現在の組を使用） */
function spawnPiece() {
  const pair = state.currentPair || randomPair();
  state.piece = {
    row: -1,
    col: Math.floor(CONFIG.cols / 2),
    rotation: 0,
    color: pair.color,
    color2: pair.color2,
  };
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
        color2: piece.color2,
      }),
    });
    if (!resp.ok) {
      throw new Error(`HTTP ${resp.status}`);
    }
    const game = await resp.json();
    state.board = game.player_board;
    state.score = game.player_score;
    state.lock = false;
    // サーバから次ターンの現在組とNEXT組を取得する
    state.currentPair = game.player_piece || randomPair();
    state.nextPieces = game.player_next || [];
    state.computerNextPieces = game.computer_next || [];
    if (game.over) {
      finishGame(game);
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

/**
 * コンピュータの一手を落下アニメーションとして描画する。
 * 手前の盤面を下地に、コンピュータの2個組ぷよを上から着地行(target_row)まで
 * requestAnimationFrame で落下させ、完了後に最終盤面へ切り替える。
 *
 * @param {Array<Array<number|null>>} prevBoard コンピュータの手前の盤面。
 * @param {Object} move コンピュータの一手 {col, color, color2, rotation, target_row}。
 * @param {Array<Array<number|null>>} finalBoard 手適用後の最終盤面。
 * @param {Function} [onComplete] アニメ完了時に呼ばれるコールバック。
 */
function animateComputerDrop(prevBoard, move, finalBoard, onComplete) {
  cancelComputerAnim();
  if (!move || move.target_row == null) {
    if (onComplete) onComplete();
    return;
  }
  state.computerAnimating = true;
  const ctx = $("computer-canvas").getContext("2d");
  const cell = CONFIG.cellSize;
  const target = move.target_row;
  const baseCol = move.col;
  const rotation = move.rotation || 0;
  const offsets = pieceOffsets(rotation);
  const colors = [move.color, move.color2];
  const colorHexes = colors.map(
    (c) => (c != null ? CONFIG.colors[c] || "#fff" : "#fff")
  );
  // 2フレームで1行ずつ落下させる（13行で約0.5秒の見やすい速度）
  const framesPerRow = 2;
  let row = -1;
  let frameCount = 0;

  const step = () => {
    // コンピュータの手前の盤面を下地として再描画（最終盤面はまだ反映しない）
    drawBoard("computer-canvas", prevBoard, false);
    // 落下中の2個組を描画（盤内のみ表示）
    for (let i = 0; i < offsets.length; i += 1) {
      const r = row + offsets[i][0];
      const c = baseCol + offsets[i][1];
      if (r >= 0 && r < CONFIG.rows && c >= 0 && c < CONFIG.cols) {
        paintCell(ctx, c, r, cell, colorHexes[i], colors[i]);
      }
    }
    if (row < target && !state.over) {
      frameCount += 1;
      if (frameCount >= framesPerRow) {
        frameCount = 0;
        row += 1;
      }
      state.computerAnimFrame = requestAnimationFrame(step);
      return;
    }
    // 着地：アニメ完了とし、最終盤面へ切り替え
    state.computerAnimating = false;
    state.computerAnimFrame = null;
    state.computerBoard = finalBoard;
    render();
    if (onComplete) onComplete();
  };
  state.computerAnimFrame = requestAnimationFrame(step);
}

/** 実行中のコンピュータ落下アニメーションをキャンセルする */
function cancelComputerAnim() {
  if (state.computerAnimFrame) {
    cancelAnimationFrame(state.computerAnimFrame);
    state.computerAnimFrame = null;
  }
  state.computerAnimating = false;
}

/** CPU進行のポーリングを開始する（1ゲームにつき1つ） */
function startCpuPolling() {
  stopCpuPolling();
  pollGame();
  state.cpuPollTimer = setInterval(pollGame, CONFIG.cpuPollMs);
}

/** CPU進行のポーリングを停止する */
function stopCpuPolling() {
  if (state.cpuPollTimer) {
    clearInterval(state.cpuPollTimer);
    state.cpuPollTimer = null;
  }
}

/**
 * サーバからCPU進行を取得し、未再生の手をキューへ積む。
 * クライアントは lastComputerSeq をACKとして送り、未達手（seq > after_seq）を
 * 1手ずつ受け取って再生する。応答が失われても seq が進まないため欠落しない。
 */
async function pollGame() {
  if (!state.gameId || state.over) return;
  try {
    const resp = await fetch(
      `/api/game/${state.gameId}?after_seq=${state.lastComputerSeq}`
    );
    if (!resp.ok) return;
    const game = await resp.json();
    // 未再生のCPU手をキューへ積む（重複・順序は seq で判定）
    const pending = (game.computer_moves || []).filter(
      (m) => m.seq > state.lastComputerSeq
    );
    if (pending.length > 0) {
      state.computerMoveQueue.push(...pending);
      state.lastComputerSeq = pending[pending.length - 1].seq;
    }
    // NEXT表示とスコアは常に最新へ追従する
    state.computerNextPieces = game.computer_next || [];
    state.computerScore = game.computer_score;
    state.board = game.player_board;
    state.score = game.player_score;
    if (game.over) {
      // キューが空になった時点で結果を表示する（再生中のCPU手は最後まで表示）
      state.pendingResult = game.result;
      stopAutoDrop();
    }
    // キューが空なら最新の盤面をそのまま表示する
    if (!state.computerPlaying && state.computerMoveQueue.length === 0) {
      state.computerBoard = game.computer_board;
    }
    render();
    playComputerQueue();
    finishPendingResultIfIdle();
  } catch (err) {
    console.error("CPU進行の取得に失敗", err);
  }
}

/**
 * 積まれているCPU手を1手ずつ順番に落下アニメで再生する。
 * 複数手が同時に届いた場合も、すべての手を欠落なく表示する（FIFO）。
 * 各手には手適用後の盤面snapshotが含まれ、直前の手の結果が次の手の下地になる。
 */
function playComputerQueue() {
  if (state.computerPlaying || state.over || state.computerMoveQueue.length === 0) {
    return;
  }
  state.computerPlaying = true;
  const next = () => {
    const entry = state.computerMoveQueue.shift();
    if (!entry) {
      state.computerPlaying = false;
      // 終了待ちがあれば再生後に結果を表示する
      finishPendingResultIfIdle();
      return;
    }
    const prevBoard = state.computerBoard;
    const move = {
      col: entry.col,
      color: entry.color,
      color2: entry.color2,
      rotation: entry.rotation,
      target_row: entry.target_row,
    };
    // 手ごとのsnapshotで盤面・スコアを更新してから次の手へ進む
    const applyAndNext = () => {
      state.computerBoard = entry.computer_board;
      state.computerScore = entry.computer_score;
      state.board = entry.player_board;
      state.score = entry.player_score;
      render();
      next();
    };
    animateComputerDrop(prevBoard, move, entry.computer_board, applyAndNext);
  };
  next();
}

/**
 * 再生・ポーリングのアイドル時に、保留中の終了結果を表示する。
 * CPU手の再生中（computerPlaying）や未再生手が残っている間は何もしない。
 */
function finishPendingResultIfIdle() {
  if (
    !state.pendingResult ||
    state.computerPlaying ||
    state.computerMoveQueue.length > 0 ||
    state.over
  ) {
    return;
  }
  const result = state.pendingResult;
  state.pendingResult = null;
  state.over = true;
  state.result = result;
  stopCpuPolling();
  cancelComputerAnim();
  render();
  $("game-status").textContent = `結果: ${resultLabel(result)}`;
  saveScore(result);
  showResult(result);
}

/** ゲーム終了時の共通処理（ポーリング停止・結果表示・スコア保存） */
function finishGame(game) {
  if (state.over) return;
  state.over = true;
  state.result = game.result;
  stopAutoDrop();
  stopCpuPolling();
  cancelComputerAnim();
  state.computerBoard = game.computer_board;
  state.board = game.player_board;
  state.computerScore = game.computer_score;
  state.score = game.player_score;
  render();
  $("game-status").textContent = `結果: ${resultLabel(game.result)}`;
  saveScore(game.result);
  showResult(game.result);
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
  drawNextPieces();
  const scoreEl = $("score-display");
  if (scoreEl) {
    scoreEl.textContent = `スコア: ${state.score}`;
  }
}

/** NEXTぷよプレビューを2つの小さなCanvasへ描画する（組は独立2色） */
function drawNextPieces() {
  for (let i = 0; i < 2; i += 1) {
    const canvas = $(`next-canvas-${i + 1}`);
    let pair = state.nextPieces[i];
    drawPairPreview(canvas, pair);
    const cCanvas = $(`next-canvas-c${i + 1}`);
    let cPair = state.computerNextPieces[i];
    drawPairPreview(cCanvas, cPair);
  }
}

/** NEXTぷよ1組を小さなCanvasへ（回転0・横並び）描画する */
function drawPairPreview(canvas, pair) {
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  if (!pair) {
    pair = { color: undefined, color2: undefined };
  }
  const cell = CONFIG.cellSize;
  const cells = [[0, 0], [0, 1]];
  const colors = [pair.color, pair.color2];
  // ぷよ径がセルより大きい場合は枠へ収まるよう、中央へ寄せて描画する
  // （先頭の球が枠の左・上で切れないように pad 分だけ平行移動）
  const radius = (cell / 2) * CONFIG.puyoScale;
  const pad = Math.max(0, radius - cell / 2);
  ctx.save();
  ctx.translate(pad, pad);
  cells.forEach(([dr, dc], j) => {
    const c = dc;
    const colorVal = colors[j];
    if (colorVal != null) {
      paintCell(ctx, c, 0, cell, CONFIG.colors[colorVal] || "#fff", colorVal);
    }
  });
  ctx.restore();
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
  stopCpuPolling();
  cancelComputerAnim();
  $("result-overlay").classList.add("hidden");
  state.piece = null;
  state.nextPieces = [];
  state.computerMoveQueue = [];
  showScreen("start-screen");
  loadHighScores();
}

/** 同じ設定でゲームを再開する */
function restartGame() {
  stopCpuPolling();
  cancelComputerAnim();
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
        const imgKey = value < 0 ? "garbage" : value;
        paintCell(ctx, c, r, cell, color, imgKey);
      }
    }
  }

  if (showPiece && state.piece) {
    // 先頭セルは color、2個目は color2（回転により要素順は offsets と同じ）
    const cells = pieceCells(state.piece);
    const colors = [state.piece.color, state.piece.color2];
    cells.forEach(([r, c], i) => {
      if (c >= 0 && c < CONFIG.cols) {
        const colorVal = colors[i] ?? state.piece.color;
        paintCell(ctx, c, r, cell, CONFIG.colors[colorVal], colorVal);
      }
    });
  }
}

/**
 * セル（ぷよ）を1個を描画する。
 * 対応する画像がプリロード済みなら drawImage で描き、無い場合は円描画にフォールバックする。
 *
 * @param {CanvasRenderingContext2D} ctx 描画コンテキスト。
 * @param {number} c 列番号。
 * @param {number} r 行番号。
 * @param {number} cell セルの描画サイズ（px）。
 * @param {string} color フォールバック用の円の色。
 * @param {number|string} imgKey ぷよ画像のキー（puyoImages のキー）。null なら円描画。
 */
function paintCell(ctx, c, r, cell, color, imgKey) {
  const cx = c * cell + cell / 2;
  const cy = r * cell + cell / 2;
  const radius = (cell / 2) * CONFIG.puyoScale;
  ctx.beginPath();
  ctx.arc(cx, cy, radius, 0, 2 * Math.PI);
  ctx.fillStyle = color;
  ctx.fill();
  const img = imgKey != null ? puyoImgCache[imgKey] : null;
  if (img) {
    // 画像をセル中心基準で描画する。ソース画像が非正方形（例 red 445x535）でも
    // 縦横比を保って拡大（cover）し、丸い枠いっぱいに画像を表示する。
    // はみ出し部分は下記の clip で丸く切り取られる。
    const target = cell * CONFIG.puyoScale;
    const iw = img.naturalWidth || img.width;
    const ih = img.naturalHeight || img.height;
    const s = target / Math.min(iw, ih);
    const dw = iw * s;
    const dh = ih * s;
    const dx = c * cell + (cell - dw) / 2;
    const dy = r * cell + (cell - dh) / 2;
    ctx.save();
    ctx.beginPath();
    ctx.arc(cx, cy, radius, 0, 2 * Math.PI);
    ctx.clip();
    ctx.drawImage(img, dx, dy, dw, dh);
    ctx.restore();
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
  $("back-btn").addEventListener("click", returnToStart);
  $("restart-btn").addEventListener("click", restartGame);
  $("to-start-btn").addEventListener("click", returnToStart);
  $("move-left").addEventListener("click", () => movePiece(-1));
  $("move-right").addEventListener("click", () => movePiece(1));
  $("rotate-btn").addEventListener("click", rotatePiece);
  $("softdrop-btn").addEventListener("click", softDrop);
  $("drop-btn").addEventListener("click", hardDrop);
  document.addEventListener("keydown", onKeyDown);
  preloadPuyoImages();
  applyCanvasSizes();
  // テスト・デバッグ用に現在のゲーム状態を露出する（E2Eでポーリング検証用）
  window.__puyoState = state;
}

document.addEventListener("DOMContentLoaded", init);