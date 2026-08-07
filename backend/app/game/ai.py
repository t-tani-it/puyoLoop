# ---------------------------------------------------------------
# ai.py
# Purpose : コンピュータ（対戦相手AI）の自動プレイ決定を管理する（Why）
# Spec     : 盤面を評価し、毎手の落下列・回転を選択する（What）
# Assumption: 単純な評価関数（高さ差を最小化）を使用する（Assumption）
# I/O      : choose_move() が次手の (col, rotation) を返す（I/O）
# Caution  : 難易度によりランダム要素を含める（Caution）
# FutureWork: 連鎖予測に基づく強化学習的AIへ拡張（Future Work）
# ChangeLog: 2026-08-07 初版作成（Change Log）
# -------------------------------------------------------
import random

from .board import Board
from .piece import Piece


def choose_move(
    board: Board, color: int, rotation: int = 0, difficulty: int = 3
) -> dict:
    """次に配置する列と回転を決定する。

    Args:
        board: 現在の盤面。
        color: 配置するぷよの色。
        rotation: 基本回転。
        difficulty: 難易度（1〜5）。大きいほど賢い選択。

    Returns:
        dict: {"col": int, "rotation": int} の決定結果。
    """
    # 盤面の列高さを取得し、最も低い列を狙う単純評価。
    heights = [board.column_height(c) for c in range(board.cols)]
    min_h = min(heights)

    # 難易度が低いほどランダム性を高める（初心者向けの揺らぎ）。
    randomness = max(0, 5 - difficulty)
    if randomness > 0 and random.random() < 0.3:
        candidates = [c for c, h in enumerate(heights) if h <= min_h + 1]
        return {"col": random.choice(candidates), "rotation": rotation}

    best_col = heights.index(min_h)
    return {"col": best_col, "rotation": rotation}


def simulate_drop(board: Board, piece: Piece) -> int:
    """指定ピースが落下したときの最終行の最小値（高さ評価）を返す。

    Args:
        board: 盤面。
        piece: 落下させるピース。

    Returns:
        int: 落下後の到達行のうち、最も上（小さい行番号）。
    """
    penalty = 0
    for r, c in piece.cells():
        if not board.in_bounds(r, c):
            penalty += 100
        elif not board.is_empty(r, c):
            penalty += 50
    return penalty
