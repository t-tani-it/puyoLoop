# ---------------------------------------------------------------
# test_judge.py
# Purpose : 勝敗・ゲームオーバー判定を検証する（Why）
# Spec     : 最上行到達時の終了判定、死亡優先の勝敗、おじゃま溢れ判定を確認（What）
# Assumption: 空盤面は継続、最上行埋まれば終了（Assumption）
# I/O      : pytest テストケース（I/O）
# Caution  : 死亡があればスコアより死亡を優先する（Caution）
# FutureWork: 時間制勝敗・おじゃま撃沈の演出追加（Future Work）
# ChangeLog: 2026-08-07 初版作成（#Change Log）
# -------------------------------------------------------
from app.game.board import Board
from app.game.judge import (
    column_raises_above_top,
    decide_result,
    is_game_over,
)


def test_is_game_over_empty_board() -> None:
    """空盤面はゲームオーバーではない。"""
    board = Board(rows=4, cols=4)
    assert is_game_over(board) is False


def test_is_game_over_top_row_filled() -> None:
    """最上行にぷよがあればゲームオーバーと判定する。"""
    board = Board(rows=4, cols=4)
    board.set_cell(0, 2, 1)
    assert is_game_over(board) is True


def test_decide_result_win() -> None:
    """プレイヤーが勝っているとき win を返す。"""
    assert decide_result(False, False, 100, 50) == "win"


def test_decide_result_lose() -> None:
    """プレイヤーが負けているとき lose を返す。"""
    assert decide_result(False, False, 50, 100) == "lose"


def test_decide_result_draw() -> None:
    """同点なら draw を返す。"""
    assert decide_result(False, False, 50, 50) == "draw"


def test_decide_result_player_dead_ignores_score() -> None:
    """プレイヤー死亡はスコアが高くても lose を返す。"""
    assert decide_result(True, False, 999, 1) == "lose"


def test_decide_result_computer_dead_ignores_score() -> None:
    """コンピュータ死亡はスコアが低くても win を返す。"""
    assert decide_result(False, True, 1, 999) == "win"


def test_decide_result_both_dead_draw() -> None:
    """両方死亡なら draw を返す。"""
    assert decide_result(True, True, 10, 20) == "draw"


def test_column_raises_above_top() -> None:
    """列高さと追加数で最上部超過を判定する。"""
    board = Board(rows=4, cols=6)
    assert column_raises_above_top(board, 0, 4) is False
    assert column_raises_above_top(board, 0, 5) is True
    board.set_cell(3, 0, 1)
    assert column_raises_above_top(board, 0, 4) is True
