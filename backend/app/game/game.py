# ---------------------------------------------------------------
# game.py
# Purpose : 対戦ゲームの進行状態を管理する（Player/Computer の双方の状態）（Why）
# Spec     : ゲーム開始・手の処理・勝敗集計を提供する（What）
# Assumption: セッション毎に個別の Game インスタンスを持つ（前提）
# I/O      : Game クラス（開始・配置・結果取得メソッド）（I/O）
# Caution  : 状態はメモリ上に保持する（永続化は次フェーズ）（Caution）
# FutureWork: DB永続化・ペアマッチの拡張（Future Work）
# ChangeLog: 2026-08-07 初版作成（Change Log）
# -------------------------------------------------------
from .ai import choose_move
from .board import Board
from .judge import column_raises_above_top, decide_result, is_game_over
from .logic import resolve_chain
from .piece import Piece


class Game:
    """1対戦の進行と結果を管理する。

    Attributes:
        player_board: プレイヤー側の盤面。
        computer_board: コンピュータ側の盤面。
        difficulty: 難易度（1〜5）。
        player_score / computer_score: 各得点。
    """

    def __init__(self, difficulty: int = 3) -> None:
        self.difficulty: int = difficulty
        self.player_board: Board = Board()
        self.computer_board: Board = Board()
        self.player_score: int = 0
        self.computer_score: int = 0
        self.player_dead: bool = False
        self.computer_dead: bool = False
        self.over: bool = False

    def apply_player_result(self, grid: list[list[int | None]]) -> dict:
        """プレイヤーの盤面の消去・連鎖を反映する。

        Args:
            grid: プレイヤー盤面の2次元配列。

        Returns:
            dict: 連鎖の解決結果（resolve_chain の戻り値）。
        """
        result = resolve_chain(grid)
        self.player_board.grid = result["grid"]
        self.player_score += result["score"]
        # 連鎖で発生したおじゃまをコンピュータ盤面へ均等配分する
        self._apply_garbage(self.computer_board, result["total_garbage"])
        if is_game_over(self.player_board):
            self.player_dead = True
        self._update_over()
        return result

    def lock_player_piece(
        self, col: int, rotation: int, color: int
    ) -> tuple[bool, list[tuple[int, int]] | None]:
        """プレイヤーの2個組ピースを盤上にロック（着地）させる。

        Args:
            col: 組の基準とする列番号。
            rotation: 回転度数（0, 90, 180, 270）。
            color: ぷよの色（0〜3）。

        Returns:
            tuple: (ロック可否, ロックしたセル座標リスト)。
                配置不可能な場合は (False, None)。

        Side Effects: ロック成功時、player_board のセルを変更する。
        """
        board = self.player_board
        piece = Piece(color, row=-1, col=col, rotation=rotation)
        cells = self._compute_landing(board, piece)
        if cells is None:
            return False, None
        for r, c in cells:
            board.set_cell(r, c, color)
        return True, cells

    def _compute_landing(
        self, board: Board, piece: Piece
    ) -> list[tuple[int, int]] | None:
        """ピースが落下して静止する位置（セルリスト）を計算する。

        Args:
            board: 対象盤面。
            piece: 落下させるピース（未配置状態）。

        Returns:
            ロックするセルのリスト。配置不可能なら None。

        Side Effects: なし（盤面を変更しない）。
        """
        offsets = piece.offsets()
        last_row = board.rows - 1
        # 全オフセットが盤内に置ける基本列かをチェック
        for _, dc in offsets:
            place_col = piece.col + dc
            if not 0 <= place_col < board.cols:
                return None

        # 段落下：下へ1行下がれる限り落下し、停止地点が着地位置
        base_row = -1
        while True:
            next_base = base_row + 1
            can_move = True
            for dr, dc in offsets:
                r = next_base + dr
                c = piece.col + dc
                if r > last_row or (0 <= r < board.rows and not board.is_empty(r, c)):
                    can_move = False
                    break
            if not can_move:
                break
            base_row = next_base

        # 着地後に盤外（最上部超え）となれば配置不能
        if base_row < 0:
            return None
        cells = [(base_row + dr, piece.col + dc) for dr, dc in offsets]
        if any(r < 0 for r, _ in cells):
            return None
        if any(r >= board.rows for r, _ in cells):
            return None
        return cells

    def apply_computer_turn(self, color: int) -> dict:
        """コンピュータの手を適用する。

        Args:
            color: 配置するぷよの色。

        Returns:
            dict: コンピュータの消去結果。
        """
        move = choose_move(self.computer_board, color, difficulty=self.difficulty)
        col = move["col"]
        target_row = self.computer_board.drop_row(col)
        if target_row >= self.computer_board.rows:
            # 満杯ならゲームオーバー扱い
            self.computer_dead = True
            self._update_over()
            return {"grid": self.computer_board.grid, "max_chain": 0}

        self.computer_board.set_cell(target_row, col, color)
        result = resolve_chain(self.computer_board.grid)
        self.computer_board.grid = result["grid"]
        self.computer_score += result["score"]
        # 連鎖で発生したおじゃまをプレイヤー盤面へ均等配分する
        self._apply_garbage(self.player_board, result["total_garbage"])
        self._update_over()
        return result

    def _apply_garbage(self, board: Board, count: int) -> None:
        """おじゃまぷよ（-1）を全列へ均等に配分して上部に積む。

        配分は「base = count / cols」を全列に、余りは左列から順に +1 する。
        列の高さが最上部(rows)を超える場合はその盤面を死亡扱いにする。

        Args:
            board: 対象盤面。
            count: おじゃまぷよの個数。

        Side Effects: board のセルを変更し、可能なら死亡フラグを立てる。
        """
        if count <= 0:
            return
        base, rem = divmod(count, board.cols)
        for c in range(board.cols):
            add = base + (1 if c < rem else 0)
            if add <= 0:
                continue
            if column_raises_above_top(board, c, add):
                if board is self.player_board:
                    self.player_dead = True
                else:
                    self.computer_dead = True
                # 溢れる分は積まない（盤面は死亡で決着）
                continue
            self._stack_top(board, c, add)
        self._update_over()

    def _stack_top(self, board: Board, col: int, count: int) -> None:
        """指定列の既存高さの上に count 個のおじゃまを積む。

        Args:
            board: 対象盤面。
            col: 対象列。
            count: 積むおじゃまの個数。

        Side Effects: board のセルを変更する。
        """
        height = board.column_height(col)
        start_row = board.rows - 1 - height
        for i in range(count):
            row = start_row - i
            if row >= 0:
                board.set_cell(row, col, -1)

    def _update_over(self) -> None:
        """死亡フラグに基づきゲーム終了を更新する。

        Side Effects: self.over を設定する。
        """
        self.over = self.player_dead or self.computer_dead

    def result(self) -> str:
        """現在の勝敗結果を返す。

        死亡を優先し、両方死亡は draw、片方のみ死亡は生存側の勝ちにする。
        死亡が無ければスコア比較に降りる。

        Returns:
            str: "win" / "lose" / "draw"。
        """
        return decide_result(
            self.player_dead,
            self.computer_dead,
            self.player_score,
            self.computer_score,
        )
