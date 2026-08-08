# ---------------------------------------------------------------
# test_logic.py
# Purpose : 消去・重力・得点・おでま算式ロジックを検証する（Why）
# Spec     : 4消去、重力、連鎖解決、得点・おじゃま計算を確認（What）
# Assumption: 色=0..4、空=None、おじゃま=-1（Assumption）
# I/O      : pytest テストケース（I/O）
# Caution  : 内部関数は「コピー」を操作するよう設計（Caution）
# FutureWork: 大チェーンシナリオの拡充（Future Work）
# ChangeLog: 2026-08-07 初版作成（#Change Log）
# -------------------------------------------------------
from app.game.logic import (
    _erase_grid,
    _gravity,
    calculate_garbage,
    calculate_score,
    resolve_chain,
)


def test_calculate_score() -> None:
    """得点計算（消去数×基本点×連鎖倍率）を確認する。"""
    assert calculate_score(1, 4) == 40  # 4 × 10
    assert calculate_score(2, 4) == 80  # 2連鎖は倍
    assert calculate_score(1, 0) == 0


def test_calculate_garbage() -> None:
    """連鎖数に応じたおじゃまぷよ個数を確認する。"""
    assert calculate_garbage(0) == 0
    assert calculate_garbage(1) == 6
    assert calculate_garbage(2) == 12
    # 超連鎖は末尾の値に補正
    assert calculate_garbage(99) == 384


def test_erase_clears_connected_4() -> None:
    """縦4連結の同色ぷよが消去されることを確認する。"""
    grid = _make_grid_erase()
    new, erased, per = _erase_grid(grid)
    assert erased is True
    assert per[0] == 4


def _make_grid_erase() -> list[list[int | None]]:
    """消去用の単純な縦4連結フィールドを返す。"""
    grid = [[None] * 6 for _ in range(13)]
    # 列2に色0を縦に4つ置く（下から）
    for row in range(9, 13):
        grid[row][2] = 0
    return grid


def test_erase_counts_purple_color4() -> None:
    """色4（purple）の4連結が消去数へ計上されることを確認する。

    5色化（purple追加）後、色別の消去数配列が色数分確保されているか検証する。
    旧実装は固定4要素のため color=4 の消去がスコア・おじゃまに反映されなかった。
    """
    grid = [[None] * 6 for _ in range(13)]
    for row in range(9, 13):
        grid[row][2] = 4
    new, erased, per = _erase_grid(grid)
    assert erased is True
    assert len(per) == 5
    assert per[4] == 4
    result = resolve_chain(grid)
    assert result["total_removed"] == 4
    assert result["score"] == calculate_score(1, 4)


def test_gravity() -> None:
    """空セルへ最下部へ落ちる重力を確認する。"""
    grid = [[None] * 2 for _ in range(4)]
    grid[0][0] = 1  # 上端にあるぷよ
    fallen = _gravity(grid)
    # 上端のぷよは最下行へ移動する
    assert fallen[3][0] == 1
    assert fallen[0][0] is None


def test_resolve_chain_single() -> None:
    """1回の消去で連鎖が解決されることを確認する。"""
    grid = _make_grid_erase()
    result = resolve_chain(grid)
    assert result["max_chain"] == 1
    assert result["score"] == calculate_score(1, 4)
    assert result["total_garbage"] == 6


def test_resolve_chain_no_erase() -> None:
    """消去が起きない場合、連鎖ゼロを確認する。"""
    grid = [[None] * 6 for _ in range(13)]
    result = resolve_chain(grid)
    assert result["max_chain"] == 0
    assert result["total_garbage"] == 0
    assert result["score"] == 0
