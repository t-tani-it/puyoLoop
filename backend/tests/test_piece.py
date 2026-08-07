# ---------------------------------------------------------------
# test_piece.py
# Purpose : Piece クラスの座標・回転を検証する（Why）
# Spec     : オフセットと回転操作が正しいことを確認（What）
# Assumption: 回転は90度単位（0,90,180,270）（Assumption）
# I/O      : pytest テストケース（I/O）
# Caution  : 座標は (row,col) の tuple である（Caution）
# FutureWork: 4色分の形状定義を追加（Future Work）
# ChangeLog: 2026-08-07 初版作成（#Change Log）
# -------------------------------------------------------
from app.game.piece import Piece


def test_piece_default_offsets() -> None:
    """デフォルトは横2連結を返す。"""
    piece = Piece(color=1)
    assert piece.offsets() == [(0, 0), (0, 1)]
    assert piece.color == 1


def test_rotate_clockwise() -> None:
    """時計回り回転が360度で元に戻ることを確認する。"""
    piece = Piece(1)
    piece.rotate_clockwise()
    assert piece.rotation == 90
    assert piece.offsets() == [(0, 0), (1, 0)]
    piece.rotate_clockwise()
    assert piece.rotation == 180
    piece.rotate_clockwise()
    piece.rotate_clockwise()
    assert piece.rotation == 0


def test_rotate_counter() -> None:
    """反時計回り回転で -90 が 270 になることを確認する。"""
    piece = Piece(1)
    piece.rotate_counter()
    assert piece.rotation == 270
    assert piece.offsets() == [(0, 0), (-1, 0)]


def test_cells_reflect_position() -> None:
    """絶対座標セル（行・列）が位置を反映することを確認する。"""
    piece = Piece(2, row=3, col=2)
    assert piece.cells() == [(3, 2), (3, 3)]
