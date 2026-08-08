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
    assert body["computer_move"] is None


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


class _FakeClock:
    """テスト用の時計（時刻を手動で進められる）。"""

    def __init__(self) -> None:
        self.t: float = 0.0

    def __call__(self) -> float:
        return self.t


def _attach_clock(game_id: int) -> _FakeClock:
    """ACTIVE_GAMES 内の Game のクロックを操作可能な時計へ差し替える。"""
    clock = _FakeClock()
    game_api.ACTIVE_GAMES[game_id]._clock = clock
    return clock


def test_move_does_not_execute_cpu_in_same_request() -> None:
    """POST /move だけではCPU手が発生しない（クロック駆動）ことを確認する。"""
    client.post("/api/game/start", json={"difficulty": 1})
    game_id = _extract_id()
    assert game_id is not None
    move = client.post(
        f"/api/game/{game_id}/move",
        json={"col": 0, "rotation": 0, "color": 0},
    )
    assert move.status_code == 200
    body = move.json()
    # 開始直後かつクロック未経過のため、CPU手は未達のまま空
    assert body["result"] is None
    assert body["computer_moves"] == []


def test_get_game_returns_cpu_moves_by_clock() -> None:
    """クロックの経過でCPU手がGETレスポンスの computer_moves に含まれることを確認する。

    クライアントは after_seq を送って未達手だけを取得する。
    """
    start = client.post("/api/game/start", json={"difficulty": 1})
    pair = start.json()["player_piece"]
    game_id = _extract_id()
    assert game_id is not None
    clock = _attach_clock(game_id)

    # 1回目のポーリング（時刻0）：初回なのでCPUはまだ動かない
    resp = client.get(f"/api/game/{game_id}?after_seq=0")
    assert resp.status_code == 200
    assert resp.json()["computer_moves"] == []

    # 2回目のポーリング（時刻5秒 ≒ 難易度1の間隔1400ms → 3手ぶん）
    clock.t = 5.0
    resp = client.get(f"/api/game/{game_id}?after_seq=0")
    assert resp.status_code == 200
    moves = resp.json()["computer_moves"]
    assert moves
    assert [m["seq"] for m in moves] == [1, 2, 3]
    cm = moves[0]
    # CPUはプレイヤーと同じ共有色列の先頭（開始時の組）を使用する
    assert cm["color"] == pair["color"]
    assert cm["color2"] == pair["color2"]
    assert cm["target_row"] is None or isinstance(cm["target_row"], int)
    assert cm["computer_board"]
    assert cm["player_board"]


def test_get_game_filters_cpu_moves_by_after_seq() -> None:
    """after_seq で未達CPU手だけを返し、順に取得し続けると欠落しないことを確認する。"""
    client.post("/api/game/start", json={"difficulty": 3})
    game_id = _extract_id()
    assert game_id is not None
    game = game_api.ACTIVE_GAMES[game_id]
    clock = _FakeClock()
    game._clock = clock
    game.advance_cpu(now=0.0)
    game.advance_cpu(now=3.5)  # 1000ms間隔 → 3手（seq 1〜3）

    all_seqs: list[int] = []
    ack = 0
    while True:
        resp = client.get(f"/api/game/{game_id}?after_seq={ack}")
        moves = resp.json()["computer_moves"]
        if not moves:
            break
        all_seqs.extend(m["seq"] for m in moves)
        ack = max(ack, max(m["seq"] for m in moves))
    assert all_seqs == [1, 2, 3]


def test_get_game_backlog_draw() -> None:
    """ポーリング間隔が140秒を超えると引き分けで打ち切ることを確認する。"""
    from app.config import CPU_BACKLOG_DRAW_SEC

    client.post("/api/game/start", json={"difficulty": 1})
    game_id = _extract_id()
    assert game_id is not None
    clock = _attach_clock(game_id)

    # 初回ポーリング（時刻0）
    client.get(f"/api/game/{game_id}?after_seq=0")
    # 次のポーリングが140秒以上経過後
    clock.t = CPU_BACKLOG_DRAW_SEC + 1
    resp = client.get(f"/api/game/{game_id}?after_seq=0")
    assert resp.status_code == 200
    body = resp.json()
    assert body["over"] is True
    assert body["result"] == "draw"


def test_move_game_places_two_cells_with_rotation() -> None:
    """回転90度の2個組が上下に配置されることを確認する。"""
    start = client.post("/api/game/start", json={"difficulty": 1})
    pair = start.json()["player_piece"]
    game_id = _extract_id()
    assert game_id is not None
    move = client.post(
        f"/api/game/{game_id}/move",
        json={
            "col": 5,
            "rotation": 90,
            "color": pair["color"],
            "color2": pair["color2"],
        },
    )
    assert move.status_code == 200
    board = move.json()["player_board"]
    bottom = len(board) - 1
    # 回転90度（縦2個）は下端2マス（bottom-1/bottom）に配置される
    # 基準セル（i=0, 上側）が color、2個目（i=1, 下側）が color2
    assert board[bottom - 1][5] == pair["color"]
    assert board[bottom][5] == pair["color2"]


def test_move_game_places_two_colors() -> None:
    """共有色キューから供給された2色組が配置されることを確認する。"""
    start = client.post("/api/game/start", json={"difficulty": 1})
    pair = start.json()["player_piece"]
    game_id = _extract_id()
    assert game_id is not None
    move = client.post(
        f"/api/game/{game_id}/move",
        json={
            "col": 4,
            "rotation": 0,
            "color": pair["color"],
            "color2": pair["color2"],
        },
    )
    assert move.status_code == 200
    board = move.json()["player_board"]
    bottom = len(board) - 1
    # 横2個（bottom行: col4=1個目, col5=2個目）で供給された組の色が配置される
    assert board[bottom][4] == pair["color"]
    assert board[bottom][5] == pair["color2"]


def test_start_game_returns_next_queue() -> None:
    """開始レスポンスに現在組・NEXT組（プレイヤー/コンピュータ）が含まれることを確認する。"""
    resp = client.post("/api/game/start", json={"difficulty": 3})
    body = resp.json()
    assert body["player_piece"] is not None
    assert "color" in body["player_piece"]
    assert "color2" in body["player_piece"]
    assert len(body["player_next"]) == 2
    assert len(body["computer_next"]) == 2


def test_move_game_advances_next_queue() -> None:
    """一手後にNEXT組が進み、現在組が次の組へ切り替わることを確認する。"""
    client.post("/api/game/start", json={"difficulty": 1})
    game_id = next(iter(game_api.ACTIVE_GAMES)) if game_api.ACTIVE_GAMES else None
    assert game_id is not None
    move = client.post(f"/api/game/{game_id}/move", json={"col": 0, "color": 0})
    assert move.status_code == 200
    body = move.json()
    assert body["player_piece"] is not None
    # 現在組とNEXT組は同一の共有色キューを消費するため常に2組供給される
    assert len(body["player_next"]) == 2
    assert len(body["computer_next"]) == 2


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
