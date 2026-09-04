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

from app.game.ai import (
    _build_score,
    _compute_landing,
    _lookahead_best_chain,
    _shape_score,
    choose_move,
    is_terminal_height,
    simulate_drop,
)
from app.game.board import Board
from app.game.logic import resolve_chain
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
    # 高さ: [2,2,2,2,2,1,1,0] の不均等盤面を作る。
    # 実盤面を模し、横方向に4連結しないよう列ごとに段違いで色を配置する
    # （同色が横に並ぶと連鎖してしまい、平坦度の検証が崩れるため）。
    for c in range(5):
        board.set_cell(13, c, c % 2)
        board.set_cell(14, c, c % 2)
    board.set_cell(14, 5, 1)
    board.set_cell(14, 6, 1)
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


def _simulate_move_chain(
    board: Board, move: dict, color: int, color2: int
) -> int:
    """choose_move の結果を配置・連鎖解決し、最大連鎖数を返す。

    Args:
        board: 現在の盤面。
        move: choose_move の返す {"col": int, "rotation": int}。
        color: 1個目のぷよの色。
        color2: 2個目のぷよの色。

    Returns:
        int: 配置・連鎖解決後の最大連鎖数。
    """
    simulated = Board(rows=board.rows, cols=board.cols)
    simulated.grid = [row[:] for row in board.grid]
    piece = Piece(color, row=-1, col=move["col"], rotation=move["rotation"])
    cells = _compute_landing(simulated, piece)
    assert cells is not None
    for i, (r, c) in enumerate(cells):
        simulated.set_cell(r, c, color if i == 0 else color2)
    return resolve_chain(simulated.grid)["max_chain"]


def test_choose_move_prefers_chain() -> None:
    """連鎖を作れる手を難易度5が優先することを確認する。"""
    board = Board(rows=15, cols=8)
    # 列4に color0 が3連結（row12/13/14）→ その上に重ねると4連結＝連鎖する
    board.set_cell(12, 4, 0)
    board.set_cell(13, 4, 0)
    board.set_cell(14, 4, 0)
    move = choose_move(board, color=0, difficulty=5)
    assert _simulate_move_chain(board, move, color=0, color2=0) >= 1


def test_choose_move_uses_color2_for_chain() -> None:
    """2個目の色が連鎖を完成させる手を難易度5が選ぶことを確認する。

    縦2個組を重ねることで color0 を4連結にするのは「2個目の色」のみ。
    同じ手でも2個目を color1 に置き換えると連鎖しないことを確認する。
    """
    board = Board(rows=15, cols=8)
    # 列4に color0 が3連結（row12/13/14）
    board.set_cell(12, 4, 0)
    board.set_cell(13, 4, 0)
    board.set_cell(14, 4, 0)
    move = choose_move(board, color=1, color2=0, difficulty=5)
    assert _simulate_move_chain(board, move, color=1, color2=0) >= 1
    assert _simulate_move_chain(board, move, color=1, color2=1) == 0


def test_lookahead_best_chain_detects_future_chain() -> None:
    """2手読みが、自分が置かない列の既存3連結を次手で連鎖できることを検出する。

    列2に color0 が3連結。現在の手（color1縦2個）を同色の無い遠い列7へ置いても
    即時連鎖しないが、次手に color0 の2個組が来れば列2の3連結に重ねて連鎖できる。
    _lookahead_best_chain が2手目の連鎖数（>=1）を返すことを確認する。
    """
    board = Board(rows=15, cols=8)
    board.set_cell(12, 2, 0)
    board.set_cell(13, 2, 0)
    board.set_cell(14, 2, 0)
    cells = [(13, 7), (14, 7)]
    chain2 = _lookahead_best_chain(
        board, cells, color=1, color2=1, next_color=0, next_color2=0
    )
    assert chain2 >= 1


def test_choose_move_difficulty5_with_next_pair() -> None:
    """next_pair を渡した難易度5は着地可能な手を返す（回帰・フォールバック不要）。"""
    board = Board(rows=15, cols=8)
    move = choose_move(
        board, color=1, color2=1, difficulty=5, next_pair=(0, 0)
    )
    piece = Piece(1, row=-1, col=move["col"], rotation=move["rotation"])
    assert _compute_landing(board, piece) is not None


def test_build_score_difficulty4_prefers_future_chain() -> None:
    """難易度4は将来連鎖（chain2）が大きい手を優先する。

    同一の連鎖数・おじゃま・形状で chain2 のみ異なる場合、
    chain2 が大きい方が評価タプルとして小さく（優位）なることを確認する。
    """
    score_none = _build_score(1, 12, 2, 4, 1, 0, 3, difficulty=4, chain2=0)
    score_future = _build_score(1, 12, 2, 4, 1, 0, 3, difficulty=4, chain2=2)
    assert score_future < score_none


def test_shape_score_rewards_same_color_adjacency() -> None:
    """形状スコアは同色が隣接する配置を加点（スコアを下げる）する。

    空盤面で同色2個を横並びで置く配置は -1 ずつ（計-2 程度）になり、
    離れた列に置く配置（隣接なし）よりスコアが小さく（良く）なる。
    """
    board = Board(rows=15, cols=8)
    adjacent = _shape_score(board, [(14, 3), (14, 4)], 1, 1)
    isolated = _shape_score(board, [(14, 3), (14, 5)], 2, 2)
    assert adjacent < isolated


def test_shape_score_penalizes_monotonic_staircase() -> None:
    """形状スコアは単調に増減する階段状の列高さをペナルティにする。

    空盤面に対し、左から右へ厳密に高さが増えるように2個を置く手（col0→col7を
    繋がない配置では作れないため、少なくとも階段ペナルティが働くケースを
    検証する）として、同色を斜面に置いたスコアが通常配置（0〜同色隣接）より
    悪くなることを確認する。
    """
    board = Board(rows=15, cols=8)
    # 通常: 隣接同色 → 負値（加点）。
    flat = _shape_score(board, [(14, 3), (14, 4)], 1, 1)
    # 階段風: 列 c に c+1 個積んで列高さを単調増加にする（横連結を避け単調化）
    for c in range(8):
        height = c + 1
        for r in range(height):
            board.set_cell(14 - r, c, c % 2)
    stair = _shape_score(board, [], 1, 1)
    assert stair > flat


def test_is_terminal_height() -> None:
    """上端一歩手前（rows-2）まで積まれた盤面を危険と判定する。"""
    board = Board(rows=15, cols=8)
    assert not is_terminal_height(board)
    for r in range(13):
        board.set_cell(r, 0, 1)
    assert is_terminal_height(board)
