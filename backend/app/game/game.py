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
from .judge import is_game_over
from .logic import resolve_chain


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
        # 連鎖で発生したおじゃまをコンピュータ盤面へ送る
        self._apply_garbage(self.computer_board, result["total_garbage"])
        if is_game_over(self.player_board):
            self.over = True
        return result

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
            self.over = True
            return {"grid": self.computer_board.grid, "max_chain": 0}

        self.computer_board.set_cell(target_row, col, color)
        result = resolve_chain(self.computer_board.grid)
        self.computer_board.grid = result["grid"]
        self.computer_score += result["score"]
        return result

    def _apply_garbage(self, board: Board, count: int) -> None:
        """おじゃまぷよ（-1）を盤面の下から積む。

        Args:
            board: 対象盤面。
            count: おじゃまぷよの個数。

        Side Effects: board を変更する。
        """
        placed = 0
        for r in range(board.rows - 1, -1, -1):
            if placed >= count:
                break
            for c in range(board.cols):
                if placed >= count:
                    break
                if board.is_empty(r, c):
                    board.set_cell(r, c, -1)
                    placed += 1

    def result(self) -> str:
        """現在の勝敗結果を返す。

        Returns:
            str: "win" / "lose" / "draw"。
        """
        if self.player_score > self.computer_score:
            return "win"
        if self.player_score < self.computer_score:
            return "lose"
        return "draw"
