# ---------------------------------------------------------------
# logic.py
# Purpose : 連鎖・消去・重力・得点の盤面ロジックを管理する（Why）
# Spec     : 落下後の消去判定を行い、連鎖処理と得点算出を提供する（What）
# Assumption: ぷよの色は0〜4、おじゃまは -1、空は None（Assumption）
# I/O      : 消去結果・連鎖結果・得点を返す関数群（I/O）
# Caution  : 盤面は非破壊的に新しい配列を返す（Caution）
# FutureWork: おじゃまの降下処理を追加（Future Work）
# ChangeLog: 2026-08-07 初版作成（Change Log）
# -------------------------------------------------------
from __future__ import annotations

from ..config import BOARD_CONFIG, CHAIN_GARBAGE, SCORE_PER_PUYO

# 4方向チェックの移動ベクトル（上下左右）
DIRECTIONS = [(-1, 0), (1, 0), (0, -1), (0, 1)]


def _erase_grid(
    grid: list[list[int | None]],
) -> tuple[list[list[int | None]], bool, list[int]]:
    """4つ以上連結した同色ぷよを消去する。

    Args:
        grid: 盤面の2次元配列。

    Returns:
        tuple: (新しい盤面, 消去したか, 各色別の消去数リスト)。

    Side Effects: なし（非破壊的に新しい盤面を返す）。
    """
    rows = len(grid)
    cols = len(grid[0])
    to_erase: set[tuple[int, int]] = set()
    # 色別の消去数は色数（puyo_colors）分だけ確保する
    removed_per_color: list[int] = [0] * BOARD_CONFIG["puyo_colors"]
    visited: set[tuple[int, int]] = set()

    for r in range(rows):
        for c in range(cols):
            val = grid[r][c]
            if val is None or val < 0 or (r, c) in visited:
                continue
            group: list[tuple[int, int]] = []
            stack: list[tuple[int, int]] = [(r, c)]
            visited.add((r, c))
            while stack:
                cr, cc = stack.pop()
                group.append((cr, cc))
                for dr, dc in DIRECTIONS:
                    nr, nc = cr + dr, cc + dc
                    if (
                        0 <= nr < rows
                        and 0 <= nc < cols
                        and (nr, nc) not in visited
                        and grid[nr][nc] == val
                    ):
                        visited.add((nr, nc))
                        stack.append((nr, nc))
            if len(group) >= 4:
                to_erase.update(group)
                if 0 <= val < len(removed_per_color):
                    removed_per_color[val] += len(group)

    erased = len(to_erase) > 0
    if not erased:
        return grid, False, removed_per_color

    new_grid = [row[:] for row in grid]
    for r, c in to_erase:
        new_grid[r][c] = None
    return new_grid, True, removed_per_color


def _gravity(grid: list[list[int | None]]) -> list[list[int | None]]:
    """空セルへぷよを落下させる。

    Args:
        grid: 盤面2次元配列。

    Returns:
        list: 落下後の盤面。
    """
    rows, cols = len(grid), len(grid[0])
    new_grid: list[list[int | None]] = [[None] * cols for _ in range(rows)]
    for c in range(cols):
        bottom = rows - 1
        for r in range(rows - 1, -1, -1):
            if grid[r][c] is not None:
                new_grid[bottom][c] = grid[r][c]
                bottom -= 1
    return new_grid


def calculate_score(chain: int, removed: int) -> int:
    """連鎖と消去数に基づいて得点を計算する。

    Args:
        chain: 連鎖数（1始まり）。
        removed: 消去したぷよの総数。

    Returns:
        int: 得点。連鎖段階が高いほど倍率が上がる。
    """
    return removed * SCORE_PER_PUYO * (2 ** max(0, chain - 1))


def calculate_garbage(chain: int) -> int:
    """連鎖数に応じて相手へ送るおじゃまぷよの個数を返す。

    Args:
        chain: 連鎖数（1始まり）。

    Returns:
        int: おじゃまぷよの個数（0以上）。超過時は最終値に補正。
    """
    if chain <= 0:
        return 0
    if chain >= len(CHAIN_GARBAGE):
        return CHAIN_GARBAGE[-1]
    return CHAIN_GARBAGE[chain]


def resolve_chain(grid: list[list[int | None]]) -> dict:
    """連鎖を最後まで解決した結果を返す。

    Args:
        grid: 盤面の元の2次元配列（空でないものを想定）。

    Returns:
        dict: 最終盤面・連鎖数・総おじゃま・総消去数・得点。
    """
    current = _gravity(grid)
    max_chain = 0
    total_garbage = 0
    total_removed = 0
    total_score = 0

    chain = 0
    while True:
        current, erased, per_color = _erase_grid(current)
        if not erased:
            break
        chain += 1
        removed = sum(per_color)
        max_chain = chain
        total_removed += removed
        total_garbage += calculate_garbage(chain)
        total_score += calculate_score(chain, removed)
        current = _gravity(current)

    return {
        "grid": current,
        "max_chain": max_chain,
        "total_garbage": total_garbage,
        "total_removed": total_removed,
        "score": total_score,
    }
