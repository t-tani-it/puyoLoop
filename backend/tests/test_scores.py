# ---------------------------------------------------------------
# test_scores_api.py
# Purpose : スコアAPI（一覧）の挙動を検証する（Why）
# Spec     : 一覧にプレイヤー名（user.name）がJOINされて返ることを確認する（What）
# Assumption: 実DB(puyoloop.db)を使うためテスト間で名前を分ける（Assumption）
# I/O      : pytest テストケース（I/O）
# Caution  : テストは一意な名前を使い、作成データは掃除して冪等にする（Caution）
# FutureWork: DBフィクスチャを導入（Future Work）
# ChangeLog: 2026-08-10 初版作成（Change Log）
# ---------------------------------------------------------------
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.db import engine
from app.main import app

client = TestClient(app)

_PREFIX = "utest_"


def _cleanup(name: str) -> None:
    """テストで作成したユーザーとそのスコアを削除して冪等にする。

    Args:
        name: 削除対象ユーザー名。
    """
    with engine.connect() as conn:
        conn.execute(
            text(
                "DELETE FROM scores WHERE user_id IN "
                "(SELECT id FROM users WHERE name = :n)"
            ),
            {"n": name},
        )
        conn.execute(text("DELETE FROM users WHERE name = :n"), {"n": name})
        conn.commit()


def test_scores_list_includes_player_name() -> None:
    """一覧APIがプレイヤー名（user.name）をJOINして返すことを確認する。"""
    name = f"{_PREFIX}score"
    _cleanup(name)
    user_resp = client.post("/api/users", json={"name": name})
    assert user_resp.status_code == 201
    user_id = user_resp.json()["id"]

    # 記録済みスコアが増えても上位に見えるよう、確実にトップへ入る高スコアを使う
    score_resp = client.post(
        "/api/scores",
        json={"user_id": user_id, "difficulty": 3, "score": 999999, "result": "win"},
    )
    assert score_resp.status_code == 201

    resp = client.get("/api/scores?limit=10")
    assert resp.status_code == 200
    entry = next((s for s in resp.json() if s["user_id"] == user_id), None)
    assert entry is not None
    assert entry["player_name"] == name
    assert entry["difficulty"] == 3
    assert entry["score"] == 999999
    _cleanup(name)


def test_score_create_returns_without_name() -> None:
    """作成レスポンスの player_name は空文字フォールバックで返ることを確認する。"""
    name = f"{_PREFIX}score2"
    _cleanup(name)
    user_resp = client.post("/api/users", json={"name": name})
    user_id = user_resp.json()["id"]

    resp = client.post(
        "/api/scores",
        json={"user_id": user_id, "difficulty": 1, "score": 10, "result": "lose"},
    )
    assert resp.status_code == 201
    assert resp.json()["player_name"] == ""
    _cleanup(name)
