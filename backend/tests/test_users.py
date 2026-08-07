# ---------------------------------------------------------------
# test_users_api.py
# Purpose : ユーザーAPIの挙動を検証する（Why）
# Spec     : 作成・一覧・重複エラーの動作を確認する（What）
# Assumption: 実DB(puyoloop.db)を使うためテスト間で名前を分ける（Assumption）
# I/O      : pytest テストケース（I/O）
# Caution  : テストは一意な名前を使い既存データを壊さない（Caution）
# FutureWork: DBフィクスチャを導入（Future Work）
# ChangeLog: 2026-08-07 初版作成（Change Log）
# ---------------------------------------------------------------
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.db import engine
from app.main import app

client = TestClient(app)

_PREFIX = "utest_"


def _cleanup_user(name: str) -> None:
    """テストで作成した既存ユーザーを削除して冪等にする。

    Args:
        name: 削除対象ユーザー名。
    """
    with engine.connect() as conn:
        conn.execute(text("DELETE FROM users WHERE name = :n"), {"n": name})
        conn.commit()


def test_create_user() -> None:
    """ユーザー作成が成功することとnameを確認する。"""
    name = f"{_PREFIX}one"
    _cleanup_user(name)
    resp = client.post("/api/users", json={"name": name})
    assert resp.status_code == 201
    assert resp.json()["name"] == name


def test_create_duplicate_user() -> None:
    """重複名で409を返すことを確認する。"""
    name = f"{_PREFIX}dup"
    _cleanup_user(name)
    client.post("/api/users", json={"name": name})
    resp = client.post("/api/users", json={"name": name})
    assert resp.status_code == 409


def test_list_users() -> None:
    """ユーザー一覧がリストで返ることを確認する。"""
    name = f"{_PREFIX}list"
    _cleanup_user(name)
    client.post("/api/users", json={"name": name})
    resp = client.get("/api/users")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)
    assert any(u["name"] == name for u in resp.json())
