/*
 * playwright.config.js
 * Purpose: フロントエンドのE2Eテスト設定を定義する（Why）
 * Spec   : Playwrightで静的ファイルサーバを立ててテストする（What）
 * Assumption: 静的ファイルは frontend/static に配置する（Assumption）
 * I/O    : Playwrightテスト設定（I/O）
 * Caution: 本番URLに依存させないこと（Caution）
 * FutureWork: WebServer で FastAPI と連携起動する（Future Work）
 * ChangeLog: 2026-08-07 初版作成（Change Log）
 */
const { defineConfig } = require("@playwright/test");

module.exports = defineConfig({
  testDir: "./tests",
  webServer: {
    // 静的ファイル配信用の簡易サーバを起動する
    command: "npx http-server ../frontend/static -p 5173",
    url: "http://localhost:5173",
    reuseExistingServer: true,
  },
  use: {
    baseURL: "http://localhost:5173",
  },
});