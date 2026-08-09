# ---------------------------------------------------------------
# test_ai.py
# Purpose : コンピュータAIの手選択を検証する（Why）
# Spec     : 平坦度評価で均等に積む、候補は必ず着地可能、ランダム性有（What）
# Assumption: 難易度で揺らぎが変わる（Assumption）
# I/O      : pytest テストケース（I/O）
# Caution  : ランダム要素を許容するため一定操作は検証しない（Caution）
# FutureWork: 連鎖予測評価を追加したときの回帰テストへ拡張（Future Work）
# ChangeLog: 2026-08-07 初版作成（Change Log）
#            2026-08-10 単列縦積み防止の回帰テストを追加（Change Log）
# ---------------------------------------------------------------
import random

from app.game.ai import _compute_landing, choose_move, simulate_drop
from app.game.board import Board
from app.game.piece import Piece


def _apply_move(board: Board, move: dict, color: int) -> list[int]:
    """choose_move の結果を盤面コピーへ実際に配置し、配置後の列高さを返す。

    選ばれた手が本当に着地してどのように積まれるかを検証するための補助関数。

    Args:
        board: 現在の盤面。
        move: choose_move の返す {"col": int, "rotation": int}。
        color: 配置するぷよの色。

    Returns:
        list[int]: 配置後の列ごとの高さ。
    """
    simulated = Board(rows=board.rows, cols=board.cols)
    simulated.grid = [row[:] for row in board.grid]
    piece = Piece(color, row=-1, col=move["col"], rotation=move["rotation"])
    cells = _compute_landing(simulated, piece)
    assert cells is not None
    for r, c in cells:
        simulated.set_cell(r, c, color)
    return [simulated.column_height(c) for c in range(simulated.cols)]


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


def test_choose_move_levels_uneven_board() -> None:
    """不均等盤面で単列縦積みにならず、平坦な列へ配置することを確認する。

    旧実装（高さ最小列＋回転0固定＋フォールバック積み）では左側の高い
    列へ縦に積み上がるため、配置後の最大高さが4以上に達してしまう。
    """
    board = Board(rows=15, cols=8)
    # 高さ: [2,2,2,2,2,1,1,0] の不均等盤面を作る
    for c in range(5):
        board.set_cell(13, c, 1)
        board.set_cell(14, c, 1)
    for c in (5, 6):
        board.set_cell(14, c, 1)
    move = choose_move(board, color=2, difficulty=5)
    heights = _apply_move(board, move, color=2)
    # 過積み（最大高さ4以上）や著しい偏り（ばらつき3以上）が無いこと
    assert max(heights) <= 3
    assert max(heights) - min(heights) <= 2


def test_choose_move_always_lands() -> None:
    """choose_move が返す手は必ず着地可能である（フォールバック不要）。"""
    random.seed(0)
    board = Board(rows=15, cols=8)
    for _ in range(30):
        move = choose_move(board, color=1, difficulty=random.randint(1, 5))
        piece = Piece(1, row=-1, col=move["col"], rotation=move["rotation"])
        assert _compute_landing(board, piece) is not None


def test_choose_move_full_board_fallback() -> None:
    """満杯盤面でも範囲内の手を返す（安全網）ことを確認する。"""
    board = Board(rows=3, cols=3)
    for r in range(3):
        for c in range(3):
            board.set_cell(r, c, 1)
    move = choose_move(board, color=0, difficulty=5)
    assert 0 <= move["col"] < board.cols
    assert move["rotation"] in (0, 90, 180, 270)


def test_simulate_drop_penalty() -> None:
    """simulate_drop が高いペナルティを返すことを確認する。"""
    board = Board(rows=3, cols=3)
    # 範囲外のピース → ペナルティが高くなる
    piece = Piece(1, row=99, col=99)
    assert simulate_drop(board, piece) > 0
