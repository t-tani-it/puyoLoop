# ---------------------------------------------------------------
# test_health.py
# Purpose : FastAPI アプリの起動・ルーティングが正しく動作するかを検証する（Why）
# Spec     : /api/health と / が正常レスポンスを返すことを確認する（What）
# Assumption: pytest + TestClient(httpx) を使用する（Assumption）
# I/O      : 各エンドポイントのステータスコード・ボディ（I/O）
# Caution  : DB 依存のテストはスコープ外（メモリDBは後続で導入）（Caution）
# Future工作: スコア・ユーザーAPIの統合テストを追加（Future Work）
# ChangeLog: 2026-08-07 初版作成（Change Log）
# ==============================
from fastapi.testclient import TestClient

from app.main import app

# テスト用のクライアント（FastAPIのテスト用ユーティリティ）
client = TestClient(app)


def test_health_check() -> None:
    """ヘルスチェックエンドポイントが ok を返すことを検証する。

    Side Effects: なし。

    Examples:
        >>> test_health_check()  # 正常時は assert が通る
    """
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_root_endpoint() -> None:
    """ルートエンドポイントがフロントエンドのHTMLを返すことを検証する。

    Side Effects: なし。

    Examples:
        >>> test_root_endpoint()
    """
    response = client.get("/")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert "ぷよループ" in response.text
