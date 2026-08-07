# ---------------------------------------------------------------
# piece.py
# Purpose : 落下する「ぷよの組」の形状と回転を表現する（Why）
# Spec     : 1組は2個のぷよ。現在位置・回転状態・色を保持する（What）
# Assumption: ビューボードは (row, col) で、row0が最上行（Assumption）
# I/O      : Piece クラスと操作関数（I/O）
# Caution  : 回転は Z / Z により 90度単位で行う（Caution）
# FutureWork: 色の個数・形状の拡張を検討（Future Work）
# ChangeLog: 2026-08-07 初版作成（Change Log）
# ---------------------------------------------------------------


class Piece:
    """落ち物の「2連ぷよ」を表す。

    Attributes:
        color: ぷぷよの色（0〜3）。
        row: 左上基準の行位置（落下中）。
        col: 左上基準の列位置。
        rotation: 回転度数（0, 90, 180, 270）。
    """

    def __init__(
        self, color: int, row: int = 0, col: int = 3, rotation: int = 0
    ) -> None:
        self.color: int = color
        self.row: int = row
        self.col: int = col
        self.rotation: int = rotation

    def offsets(self) -> list[tuple[int, int]]:
        """回転状態に応じた 2 ぷ構成のセルオフセットを返す。

        Returns:
            [(0,0), (dr, dc)] 形式の座標（左上を (0,0) とする）。
        """
        if self.rotation == 0:
            return [(0, 0), (0, 1)]
        if self.rotation == 90:
            return [(0, 0), (1, 0)]
        if self.rotation == 180:
            return [(0, 0), (0, -1)]
        return [(0, 0), (-1, 0)]

    def rotate_clockwise(self) -> None:
        """時計回りに90度回転する（Side Effects: self.rotation を変更）。"""
        self.rotation = (self.rotation + 90) % 360

    def rotate_counter(self) -> None:
        """反時計回りに90度回転する（Side Effects: self.rotation を変更）。"""
        self.rotation = (self.rotation - 90) % 360

    def cells(self) -> list[tuple[int, int]]:
        """絶対座標での2つのセル位置リストを返す。

        Returns:
            list[tuple[int, int]]：実際の (row, col) 座標。
        """
        return [(self.row + dr, self.col + dc) for dr, dc in self.offsets()]
