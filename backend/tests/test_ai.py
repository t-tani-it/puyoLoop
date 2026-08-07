# ---------------------------------------------------------------
# test_ai.py
# Purpose : コンピュータAIの手選択を検証する（Why）
# Spec     : 最もし低い列を選ぶ、ランダム性に揺らぎがある（What）
# Assumption: 難易度で揺らぎが変わる（Assumption）
# I/O      : pytest テストケース（I/O）
# Caution  : ランダム要素を許容するため一定操作は検証しない（Caution）
# FutureWork: 評価関数の賢さをテスト可能にする（Future Work）
# ChangeLog: 2026-08-07 初版作成（Change Log）
# -------------------------------------------------------
from app.game.ai import choose_move, simulate_drop
from app.game.board import Board
from app.game.piece import Piece


def test_choose_move_returns_column() -> None:
    """choose_move が列と回転を返し、列範囲内であることを確認する。"""
    board = Board(rows=6, cols=6)
    move = choose_move(board, color=1, difficulty=3)
    assert 0 <= move["col"] < board.cols
    assert move["rotation"] in (0, 90, 180, 270)


def test_choose_move_prefers_low_column() -> None:
    """低い列が選択されやすいことを確認する（完全に埋める場合）。"""
    board = Board(rows=6, cols=6)
    # 列0を高く、ほかの列を空にする（決定論的な難易度5）
    for r in range(6):
        board.set_cell(r, 0, 1)
    move = choose_move(board, color=2, difficulty=5)
    assert move["col"] != 0


def test_simulate_drop_penalty() -> None:
    """simulate_drop が高いペナルティを返すことを確認する。"""
    board = Board(rows=3, cols=3)
    # 範囲外のピース → ペナルティが高くなる
    piece = Piece(1, row=99, col=99)
    assert simulate_drop(board, piece) > 0
