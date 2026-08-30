/*
 * example.spec.js
 * 目的: フロントエンドのスタート画面UIを検証する（Why）
 * 仕様: タイトル、プレイヤー名入力、難易度、スタートボタンを確認する（What）
 * 前提: http-server が起動済み（config の webServer）（Assumption）
 * I/O : Playwright E2E テスト（I/O）
 * 注意: バックエンド未起動のためAPI呼び出しは失敗するが、UI描画は検証する（Caution）
 * 将来: バックエンド連携のゲームフローをE2E検証する（Future Work）
 * 変更: 2026-08-07 スタート画面UIの検証に更新（Change Log）
 *       2026-08-10 canvasサイズがCONFIG導出値と一致する検証を追加（Change Log）
 *       2026-08-10 NEXT canvas期待値を1.3x導出（69x39）へ更新（Change Log）
 *       2026-08-10 #game-screen 最大幅期待値を3列レイアウト分（800px）へ更新（Change Log）
 */
const { test, expect } = require("@playwright/test");

test.describe("puyoLoop スタート画面", () => {
  test("タイトルとスタートボタンが表示される", async ({ page }) => {
    await page.goto("/");
    await expect(page.locator(".title")).toHaveText("ぷよループ");
    await expect(page.locator("#start-btn")).toBeVisible();
  });

  test("プレイヤー名と難易度の入力UIがある", async ({ page }) => {
    await page.goto("/");
    await expect(page.locator("#player-name")).toBeVisible();
    await expect(page.locator("#difficulty")).toBeVisible();
    // 既定の難易度が3であること
    await expect(page.locator("#difficulty")).toHaveValue("3");
  });

  test("プレイヤー名を入力できる", async ({ page }) => {
    await page.goto("/");
    const name = page.locator("#player-name");
    await name.fill("テスト");
    await expect(name).toHaveValue("テスト");
  });
});

test.describe("puyoLoop ゲーム画面UI", () => {
  test("ゲーム画面は初期表示で隠れている", async ({ page }) => {
    await page.goto("/");
    await expect(page.locator("#game-screen")).toHaveClass(/hidden/);
  });

  test("操作ボタンとキー操作ヒントが描画されている", async ({ page }) => {
    // ゲーム画面のDOMに存在するか（表示後はhidden解除）
    await page.goto("/");
    const hint = page.locator(".controls-hint");
    await expect(hint).toHaveText(/キー操作/);
    await expect(page.locator("#rotate-btn")).toBeHidden();
  });

  test("ソフトドロップ/回転用の操作ボタンが定義されている", async ({ page }) => {
    await page.goto("/");
    await expect(page.locator("#softdrop-btn")).toBeHidden();
    await expect(page.locator("#rotate-btn")).toBeHidden();
    await expect(page.locator("#drop-btn")).toBeHidden();
  });

  test("canvasサイズがCONFIG導出値（240x450 / NEXT 69x39）と一致する", async ({ page }) => {
    await page.goto("/");
    // applyCanvasSizes() が CONFIG から自動導出したサイズに設定される（index.html直書きなし）
    await expect(page.locator("#player-canvas")).toHaveAttribute("width", "240");
    await expect(page.locator("#player-canvas")).toHaveAttribute("height", "450");
    await expect(page.locator("#computer-canvas")).toHaveAttribute("width", "240");
    await expect(page.locator("#computer-canvas")).toHaveAttribute("height", "450");
    for (const id of [
      "next-canvas-1",
      "next-canvas-2",
      "next-canvas-c1",
      "next-canvas-c2",
    ]) {
      await expect(page.locator(`#${id}`)).toHaveAttribute("width", "69");
      await expect(page.locator(`#${id}`)).toHaveAttribute("height", "39");
    }
    // #game-screen の最大幅も導出値（240*3 + 24*2 + 32 = 800px）へ追随する
    await expect(page.locator("#game-screen")).toHaveCSS("max-width", "800px");
  });
});

test.describe("puyoLoop 勝敗演出・ループUI", () => {
  test("結果オーバーレイは初期表示で隠れている", async ({ page }) => {
    await page.goto("/");
    await expect(page.locator("#result-overlay")).toHaveClass(/hidden/);
  });

  test("結果オーバーレイに再開・もどるボタンが定義されている", async ({ page }) => {
    await page.goto("/");
    await expect(page.locator("#restart-btn")).toBeHidden();
    await expect(page.locator("#to-start-btn")).toBeHidden();
  });

  test("コンピュータ盤面のCanvasが存在する", async ({ page }) => {
    await page.goto("/");
    await expect(page.locator("#computer-canvas")).toHaveCount(1);
  });

  test("NEXTぷよプレビュー用のCanvasが2つ存在する", async ({ page }) => {
    await page.goto("/");
    await expect(page.locator("#next-canvas-1")).toHaveCount(1);
    await expect(page.locator("#next-canvas-2")).toHaveCount(1);
  });

  test("コンピュータ用NEXTぷよプレビューのCanvasが2つ存在する", async ({ page }) => {
    await page.goto("/");
    await expect(page.locator("#next-canvas-c1")).toHaveCount(1);
    await expect(page.locator("#next-canvas-c2")).toHaveCount(1);
  });
});

/*
 * クロック駆動のCPU進行（ポーリング）をモックAPIで検証する。
 * サーバは起動せず、fetch をインターセプトして擬似レスポンスを返す。
 */
function emptyBoard() {
  return Array.from({ length: 13 }, () => Array(6).fill(null));
}

function makeGameState(id, overrides = {}) {
  const board = emptyBoard();
  board[12][0] = 1;
  return {
    game_id: id,
    player_board: emptyBoard(),
    computer_board: board,
    player_score: 0,
    computer_score: 0,
    over: false,
    result: null,
    computer_move: null,
    computer_moves: [],
    player_piece: { color: 1, color2: 2 },
    player_next: [],
    computer_next: [],
    ...overrides,
  };
}

function mockApi(page, { pollHandler }) {
  const cpuBoard = emptyBoard();
  page.route(/\/api\/users/, (route) => {
    if (route.request().method() === "POST") {
      return route.fulfill({ json: { id: 1 } });
    }
    return route.fulfill({ json: [] });
  });
  page.route(/\/api\/scores/, (route) => route.fulfill({ json: [] }));
  page.route(/\/api\/game\/start/, (route) =>
    route.fulfill({
      json: makeGameState(1, { computer_board: cpuBoard }),
    })
  );
  page.route(/\/api\/game\/1/, (route) => {
    const url = new URL(route.request().url());
    const after = parseInt(url.searchParams.get("after_seq") || "0", 10);
    if (pollHandler) {
      return pollHandler(route, cpuBoard, after);
    }
    return route.fulfill({ json: makeGameState(1, { computer_board: cpuBoard }) });
  });
}

test.describe("puyoLoop CPU同時進行（ポーリング）", () => {
  test("ポーリングでCPU手が届き、lastComputerSeq が進む", async ({ page }) => {
    await page.goto("/");
    let seq = 0;
    await mockApi(page, {
      pollHandler: (route, cpuBoard, after) => {
        seq += 1;
        const state = makeGameState(1, {
          computer_moves: [
            {
              seq,
              col: 0,
              color: 1,
              color2: 1,
              rotation: 0,
              target_row: 12,
              computer_board: cpuBoard,
              player_board: emptyBoard(),
              computer_score: 0,
              player_score: 0,
            },
          ],
        });
        return route.fulfill({ json: state });
      },
    });

    // ゲーム開始（APIはモックで成功する）
    await page.fill("#player-name", "テスト");
    await page.click("#start-btn");
    await expect(page.locator("#game-screen")).not.toHaveClass(/hidden/);

    // ポーリングでCPU手を2回以上受領し、ACK(seq)が進むこと
    await expect
      .poll(async () =>
        page.evaluate(() => window.__puyoState.lastComputerSeq)
      )
      .toBeGreaterThan(1);
  });

  test("ゲーム終了（over）で結果オーバーレイが表示される", async ({ page }) => {
    await page.goto("/");
    let moveSent = false;
    await mockApi(page, {
      pollHandler: (route, cpuBoard, after) => {
        // 実サーバ同様、over後はACK済みの手を返さない（初回のみ1手を返す）
        const state = makeGameState(1, {
          over: true,
          result: "win",
          computer_moves: moveSent
            ? []
            : [
                {
                  seq: 1,
                  col: 0,
                  color: 1,
                  color2: 1,
                  rotation: 0,
                  target_row: 12,
                  computer_board: cpuBoard,
                  player_board: emptyBoard(),
                  computer_score: 0,
                  player_score: 0,
                },
              ],
        });
        moveSent = true;
        return route.fulfill({ json: state });
      },
    });

    await page.fill("#player-name", "テスト");
    await page.click("#start-btn");
    await expect(page.locator("#result-overlay")).not.toHaveClass(/hidden/);
    await expect(page.locator("#result-label")).toHaveText("勝利！");
  });
});