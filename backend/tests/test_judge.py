# ---------------------------------------------------------------
# test_judge.py
# Purpose : 勝敗・ゲームオーバー判定を検証する（Why）
# Spec     : 最上行到達時の終了判定とスコア勝敗を確認（What）
# Assumption: 空盤面は継続、最上行埋まれば終了（Assumption）
# I/O      : pytest テストケース（I/O）
# Caution  : スコア勝敗は単純比較で win/lose/draw を返す（Caution）
# FutureWork: 時間制勝敗・おじゃま撃沈の判定追加（Future Work）
# ChangeLog: 2026-08-07 初版作成（#Change Log）
# -------------------------------------------------------
from app.game.board import Board
from app.game.judge import decide_result, is_game_over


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
    assert decide_result(100, 50) == "win"


def test_decide_result_lose() -> None:
    """プレイヤーが負けているとき lose を返す。"""
    assert decide_result(50, 100) == "lose"


def test_decide_result_draw() -> None:
    """同点なら draw を返す。"""
    assert decide_result(50, 50) == "draw"
