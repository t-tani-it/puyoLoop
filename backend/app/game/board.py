# ---------------------------------------------------------------
# board.py
# Purpose : ぷよの盤面（フィールド）を管理する（Why）
# Spec     : 盤面のセル状態、セル操作、座標判定を提供する（What）
# Assumption: セル値は None（空）または0〜3（色）または -1（おじゃま）（Assumption）
# I/O      : Board クラスと操作関数（I/O）
# Caution  : row0 を最上行とする（Caution）
# FutureWork: 高さ管理・落下制御をここに集約（Future Work）
# ChangeLog: 2026-08-07 初版作成（Change Log）
# -----------------------------------------------------------
from ..config import BOARD_CONFIG


class Board:
    """ぷよぷよ風の盤面を表現する。

    Attributes:
        rows: 全行数。
        cols: 全列数。
        grid: 2次元配列でセル状態を保持する。
    """

    def __init__(self, rows: int | None = None, cols: int | None = None) -> None:
        self.rows: int = rows if rows is not None else BOARD_CONFIG["rows"]
        self.cols: int = cols if cols is not None else BOARD_CONFIG["cols"]
        self.grid: list[list[int | None]] = [
            [None for _ in range(self.cols)] for _ in range(self.rows)
        ]

    def in_bounds(self, row: int, col: int) -> bool:
        """座標が盤面内かを判定する。

        Args:
            row: 行番号。
            col: 列番号。

        Returns:
            bool: 範囲内なら True。
        """
        return 0 <= row < self.rows and 0 <= col < self.cols

    def get(self, row: int, col: int) -> int | None:
        """指定セルの値を返す（範囲外はNone）。

        Args:
            row: 行番号。
            col: 列番号。

        Returns:
            int | None: セル値。
        """
        if not self.in_bounds(row, col):
            return None
        return self.grid[row][col]

    def set_cell(self, row: int, col: int, value: int | None) -> None:
        """指定セルに値を設定する（範囲外は無視）。

        Args:
            row: 行番号。
            col: 列番号。
            value: セル値。
        """
        if self.in_bounds(row, col):
            self.grid[row][col] = value

    def is_empty(self, row: int, col: int) -> bool:
        """指定セルが空かを判定する。

        Returns:
            bool: 空なら True。
        """
        return self.get(row, col) is None

    def is_empty_col(self, col: int) -> bool:
        """指定列が空かを判定する（全行が空）。

        Returns:
            bool: 空なら True。
        """
        return all(self.is_empty(r, col) for r in range(self.rows))

    def drop_row(self, col: int) -> int:
        """指定列にぷよが落下したときの到達行を返す。

        Args:
            col: 列番号。

        Returns:
            int: 空のセルのうち最も下の行（なければ rows）。
        """
        for r in range(self.rows - 1, -1, -1):
            if self.is_empty(r, col):
                return r
        return self.rows

    def column_height(self, col: int) -> int:
        """指定列に積まれている高さを返す。

        Args:
            col: 列番号。

        Returns:
            int: 非空セルの数。
        """
        return sum(1 for r in range(self.rows) if not self.is_empty(r, col))
