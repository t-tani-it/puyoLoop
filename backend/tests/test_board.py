# ---------------------------------------------------------------
# test_board.py
# Purpose : Board クラスの盤面操作を検証する（Why）
# Spec     : 座標判定・セル操作・落下到達行の動作を確認する（What）
# Assumption: デフォルト設定（8列15行）を使用する（Assumption）
# I/O      : pytest テストケース（I/O）
# Caution  : 内部グリッドは row0 が最上行（Caution）
# FutureWork: おじゃま盤面を含む操作の追加テスト（Future Work）
# ChangeLog: 2026-08-07 初版作成（Change Log）
# -------------------------------------------------------
from app.game.board import Board


def test_default_board_size() -> None:
    """デフォルト盤面が設定どおりのサイズを持つことを確認する。"""
    board = Board()
    assert board.rows == 15
    assert board.cols == 8


def test_in_bounds() -> None:
    """座標の範囲内外判定を確認する。"""
    board = Board(rows=4, cols=4)
    assert board.in_bounds(0, 0)
    assert board.in_bounds(3, 3)
    assert not board.in_bounds(4, 0)
    assert not board.in_bounds(-1, 2)


def test_set_and_get_cell() -> None:
    """セルの設定・取得・空判定を確認する。"""
    board = Board(rows=4, cols=4)
    assert board.is_empty(2, 2)
    board.set_cell(2, 2, 1)
    assert board.get(2, 2) == 1
    assert not board.is_empty(2, 2)
    # 範囲外は無視される
    board.set_cell(99, 99, 1)
    assert board.get(99, 99) is None


def test_drop_row_empty_column() -> None:
    """空の列では最下行（rows-1）が返ることを確認する。"""
    board = Board(rows=4, cols=4)
    assert board.drop_row(0) == 3


def test_drop_row_on_top_of_puyo() -> None:
    """既存ぷよの上に落下する到達行を確認する。"""
    board = Board(rows=4, cols=4)
    board.set_cell(3, 0, 1)
    assert board.drop_row(0) == 2


def test_column_height() -> None:
    """列の高さ計算を確認する。"""
    board = Board(rows=4, cols=4)
    board.set_cell(3, 0, 1)
    board.set_cell(2, 0, 2)
    assert board.column_height(0) == 2
    assert board.column_height(1) == 0
