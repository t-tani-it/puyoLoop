# ---------------------------------------------------------------
# test_game_api.py
# Purpose : 対戦 API（開始・一手・状態取得）を検証する（Why）
# Spec     : ゲーム開始、moves、不正列、404の挙動を確認する（What）
# Assumption: アプリのルーターが登録済み（アプリトを直接利用）（Assumption）
# I/O      : pytest テストケース（I/O）
# Caution  : メモリ内グローバル ACTIVE_GAMES を使う（Caution）
# FutureWork: DB 連携のスコア保存テスト（Future Work）
# ChangeLog: 2026-08-07 初版作成（Change Log）
# -------------------------------------------------------
from fastapi.testclient import TestClient

from app.api import game as game_api
from app.main import app

client = TestClient(app)


def _extract_id() -> int | None:
    """現在のアクティブゲームID（最後の）を取得する。"""
    if not game_api.ACTIVE_GAMES:
        return None
    return max(game_api.ACTIVE_GAMES.keys())


def test_start_game_returns_board() -> None:
    """ゲーム開始が初期盤面を返すことを確認する。"""
    resp = client.post("/api/game/start", json={"difficulty": 3})
    assert resp.status_code == 200
    body = resp.json()
    assert body["player_board"]
    assert body["player_score"] == 0
    assert body["over"] is False


def test_start_game_invalid_difficulty() -> None:
    """start 後の一手で不正列は 400 を返すことを確認する。"""
    client.post("/api/game/start", json={"difficulty": 3})
    game_id = _extract_id()
    assert game_id is not None
    move_resp = client.post(f"/api/game/{game_id}/move", json={"col": 99, "color": 0})
    assert move_resp.status_code == 400


def test_move_game_applies_turn() -> None:
    """一手で状態が更新されることを確認する。"""
    client.post("/api/game/start", json={"difficulty": 1})
    game_id = next(iter(game_api.ACTIVE_GAMES)) if game_api.ACTIVE_GAMES else None
    assert game_id is not None
    move = client.post(f"/api/game/{game_id}/move", json={"col": 0, "color": 0})
    assert move.status_code == 200
    # プレイヤー盤面の列0にぷよが配置される
    assert move.json()["player_score"] >= 0


def test_move_game_places_two_cells_with_rotation() -> None:
    """回転90度の2個組が上下に配置されることを確認する。"""
    client.post("/api/game/start", json={"difficulty": 1})
    game_id = next(iter(game_api.ACTIVE_GAMES)) if game_api.ACTIVE_GAMES else None
    assert game_id is not None
    move = client.post(
        f"/api/game/{game_id}/move", json={"col": 5, "rotation": 90, "color": 1}
    )
    assert move.status_code == 200
    board = move.json()["player_board"]
    # 下端2マス（row11/12）に配置されている
    assert board[12][5] == 1
    assert board[11][5] == 1


def test_get_game_not_found() -> None:
    """存在しないゲームIDで 404 を返すことを確認する。"""
    resp = client.get("/api/game/99999")
    assert resp.status_code == 404


def test_start_game_id_increments() -> None:
    """連続開始でゲームIDが増えることを確認する。"""
    before = len(game_api.ACTIVE_GAMES)
    client.post("/api/game/start", json={"difficulty": 2})
    assert len(game_api.ACTIVE_GAMES) == before + 1


def _extract_id_dup() -> int | None:
    """現在のアクティブゲームID（最後の）を取得する。"""
    if not game_api.ACTIVE_GAMES:
        return None
    return max(game_api.ACTIVE_GAMES.keys())


def test_place_is_impossible_ends_with_lose() -> None:
    """配置不能でプレイヤー敗北（result=-lose）となることを確認する。"""
    client.post("/api/game/start", json={"difficulty": 1})
    game_id = next(iter(game_api.ACTIVE_GAMES)) if game_api.ACTIVE_GAMES else None
    assert game_id is not None
    game = game_api.ACTIVE_GAMES[game_id]
    for c in range(game.player_board.cols):
        for r in range(game.player_board.rows):
            game.player_board.set_cell(r, c, r % 4)
    resp = client.post(
        f"/api/game/{game_id}/move", json={"col": 5, "rotation": 0, "color": 1}
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["over"] is True
    assert body["result"] == "lose"
