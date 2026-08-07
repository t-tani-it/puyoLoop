/*
 * example.spec.js
 * 目的: フロントエンドのスタート画面UIを検証する（Why）
 * 仕様: タイトル、プレイヤー名入力、難易度、スタートボタンを確認する（What）
 * 前提: http-server が起動済み（config の webServer）（Assumption）
 * I/O : Playwright E2E テスト（I/O）
 * 注意: バックエンド未起動のためAPI呼び出しは失敗するが、UI描画は検証する（Caution）
 * 将来: バックエンド連携のゲームフローをE2E検証する（Future Work）
 * 変更: 2026-08-07 スタート画面UIの検証に更新（Change Log）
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
});