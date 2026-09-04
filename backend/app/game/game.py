# ---------------------------------------------------------------
# game.py
# Purpose : 対戦ゲームの進行状態を管理する（Player/Computer の双方の状態）（Why）
# Spec     : ゲーム開始・手の処理・勝敗集計・クロック駆動のCPU自動進行を提供する（What）
# Assumption: セッション毎に個別の Game インスタンスを持つ（前提）
# I/O      : Game クラス（開始・配置・CPU進行・結果取得メソッド）（I/O）
# Caution  : 状態はメモリ上に保持する（永続化は次フェーズ）（Caution）
#            CPUはサーバ内蔵クロックで自走し、CPU手の履歴をsnapshot付きで保持する
# FutureWork: DB永続化・ペアマッチの拡張（Future Work）
# ChangeLog: 2026-08-07 初版作成（Change Log）
#            2026-08-08 共有色キューと2色コンピュータ手を追加（Change Log）
#            2026-08-08 カーソル分離とクロック駆動の同時進行（Change Log）
# ---------------------------------------------------------------
import random
import time
from collections.abc import Callable

from ..config import CPU_BACKLOG_DRAW_SEC, CPU_INTERVAL_MS
from .ai import choose_move
from .board import Board
from .judge import column_raises_above_top, decide_result, is_game_over
from .logic import resolve_chain
from .piece import Piece

# ---- 設定値 ----
# ぷよの色数（0〜4）。フロント CONFIG.colors と一致させる。
_PALETTE_COUNT: int = 5
# 共有色キューの初期長（ロングゲーム途中でも不足しないよう余裕を持たせる）
_QUEUE_INITIAL_SIZE: int = 16
# 不足時に追加補充する色ペア数
_QUEUE_REFILL_SIZE: int = 8


class Game:
    """1対戦の進行と結果を管理する。

    Attributes:
        player_board: プレイヤー側の盤面。
        computer_board: コンピュータ側の盤面。
        difficulty: 難易度（1〜5）。CPU手の速度と直結する。
        player_score / computer_score: 各得点。
        color_queue: 生成した共有色キーの組列。
            プレイヤーとCPUは別々のカーソルで消費する。
        player_index / cpu_index: プレイヤー・CPUそれぞれの色キュー消費位置。
        computer_move_log: CPU手の履歴（seq順）。ポーリング再生用のsnapshotを保持する。
    """

    def __init__(
        self,
        difficulty: int = 3,
        color_sequence: list[tuple[int, int]] | None = None,
        clock: Callable[[], float] | None = None,
    ) -> None:
        self.difficulty: int = difficulty
        self.player_board: Board = Board()
        self.computer_board: Board = Board()
        self.player_score: int = 0
        self.computer_score: int = 0
        self.player_dead: bool = False
        self.computer_dead: bool = False
        self.backlog_draw: bool = False
        self.over: bool = False
        # 直近のコンピュータ手（後方互換・落下アニメ描画用）。未着手時は None
        self.computer_move: dict[str, int | None] | None = None
        # CPU手の履歴（seq順）。未達の手を1手ずつ再生できるようsnapshotを保持する
        self.computer_move_log: list[dict] = []
        # 共有色キュー（テスト用に明示的な列も注入可能）
        self.color_queue: list[tuple[int, int]] = (
            list(color_sequence)
            if color_sequence is not None
            else self._generate_pairs(_QUEUE_INITIAL_SIZE)
        )
        # プレイヤーとCPUは同じ色列を別々に消費する
        self.player_index: int = 0
        self.cpu_index: int = 0
        self._computer_seq: int = 0
        # CPUの次の手の実行予定時刻（monotonic秒）。注入可能なclock（テスト用）
        self._clock: Callable[[], float] = (
            clock if clock is not None else time.monotonic
        )
        self._next_cpu_at: float | None = None
        self._last_sync_at: float | None = None

    # ---- 共有色キューの操作 ----
    def _generate_pairs(self, count: int) -> list[tuple[int, int]]:
        """指定個数のランダムな2個組（色ペア）を生成する。

        組の2色は独立にランダムに選ぶ（同色でも異色でもよい）。

        Args:
            count: 生成する組数。

        Returns:
            list[tuple[int, int]]: (color, color2) のリスト。

        Side Effects: なし（random のみ使用）。
        """
        return [
            (
                random.randrange(_PALETTE_COUNT),
                random.randrange(_PALETTE_COUNT),
            )
            for _ in range(count)
        ]

    def _ensure_queue(self, needed: int) -> None:
        """必要個数分の組が色キューに存在するよう不足分を補充する。

        Args:
            needed: 必要とされる組数（インデックス+1）。

        Side Effects: self.color_queue の末尾へ追加する。
        """
        while len(self.color_queue) < needed:
            self.color_queue.extend(self._generate_pairs(_QUEUE_REFILL_SIZE))

    def current_pair(self) -> tuple[int, int]:
        """プレイヤーが使用する組（プレイヤーカーソル位置）を返す。

        Returns:
            tuple[int, int]: プレイヤーが使用する (color, color2)。

        Side Effects: 必要に応じて色キューを補充する。
        """
        self._ensure_queue(self.player_index + 1)
        return self.color_queue[self.player_index]

    def computer_pair(self) -> tuple[int, int]:
        """CPUが使用する組（CPUカーソル位置）を返す。

        Returns:
            tuple[int, int]: CPUが使用する (color, color2)。

        Side Effects: 必要に応じて色キューを補充する。
        """
        self._ensure_queue(self.cpu_index + 1)
        return self.color_queue[self.cpu_index]

    def player_next_pairs(self, count: int = 2) -> list[tuple[int, int]]:
        """プレイヤーのNEXT表示用の組（プレイヤーカーソルの先）を返す。

        Args:
            count: 返す組の個数。

        Returns:
            list[tuple[int, int]]: プレイヤーのNEXT組リスト。
        """
        self._ensure_queue(self.player_index + 1 + count)
        return self.color_queue[self.player_index + 1 : self.player_index + 1 + count]

    def computer_next_pairs(self, count: int = 2) -> list[tuple[int, int]]:
        """CPUのNEXT表示用の組（CPUカーソルの先）を返す。

        Args:
            count: 返す組の個数。

        Returns:
            list[tuple[int, int]]: CPUのNEXT組リスト。
        """
        self._ensure_queue(self.cpu_index + 1 + count)
        return self.color_queue[self.cpu_index + 1 : self.cpu_index + 1 + count]

    def advance_queue(self) -> None:
        """プレイヤーの使用組を消費し、次の組へ進める。

        Side Effects: self.player_index を1進める。
        """
        self.player_index += 1

    def advance_cpu_queue(self) -> None:
        """CPUの使用組を消費し、次の組へ進める。

        Side Effects: self.cpu_index を1進める。
        """
        self.cpu_index += 1

    # ---- CPU クロック駆動の自動進行 ----
    def advance_cpu(self, now: float | None = None) -> None:
        """経過クロックに応じてCPUの手を実行する。

        CPUは難易度ごとの間隔(CPU_INTERVAL_MS)で1手ずつ自動実行する。
        1回の呼び出しで複数の手が実行可能（長時間経過時）。

        クライアントのポーリング間隔（直前の呼び出しからの経過）が
        CPU_BACKLOG_DRAW_SEC を超える場合は、巻き戻しをせず引き分けとする
        （140秒分の手をまとめて実行するとCPU盤面へ大量に降り積もるため）。

        Args:
            now: 現在時刻（monotonic秒）。省略時は内部clockを使用。

        Side Effects: computer_board/score を更新する。条件を満たすと
            backlog_draw を設定して _update_over() を実行する。
        """
        now = self._clock() if now is None else now
        # クライアントの無反応時間が引き分け閾値を超えたら積み直しを止める
        if self._last_sync_at is not None:
            gap = now - self._last_sync_at
            if gap >= CPU_BACKLOG_DRAW_SEC and not self.over:
                self.backlog_draw = True
                self._update_over()
        self._last_sync_at = now
        if self.over:
            return

        interval_sec = CPU_INTERVAL_MS[self.difficulty] / 1000.0
        if self._next_cpu_at is None:
            # 初回は「現在時刻＋1間隔」を次回の予定とする（即実行しない）
            self._next_cpu_at = now + interval_sec
            return
        # 予定より遅れている手をまとめて消化する
        while now >= self._next_cpu_at and not self.over:
            # 生起時刻は「その手の予定時刻」として記録する（遅延分を正確に再生用）
            at = self._next_cpu_at
            pair = self.computer_pair()
            self.apply_computer_turn(pair[0], pair[1], at=at)
            self.advance_cpu_queue()
            self._next_cpu_at += interval_sec

    def pending_moves(self, after_seq: int) -> list[dict]:
        """未達（クライアントが受領していない）CPU手のリストを返す。

        Args:
            after_seq: クライアントが最後に受領した seq。

        Returns:
            list[dict]: seq > after_seq の CPU 手（生起順）。
        """
        return [m for m in self.computer_move_log if m["seq"] > after_seq]

    def check_backlog_draw(
        self, after_seq: int, now: float | None = None
    ) -> None:
        """未達のCPU手が140秒を超える場合、ゲームを引き分けへ移行する。

        クライアントが相当長くポーリングしないと未達手が常に溜まり続ける。
        そのまま再生すると枚数・負荷が大きくなるため、一定時間でゲームを
        打ち切って引き分けにする。

        Args:
            after_seq: クライアントが最後に受領した seq。
            now: 現在時刻（monotonic秒）。省略時は内部clock。

        Side Effects: 条件が満たされた場合 self.backlog_draw を設定し
            _update_over() でゲーム終了へ遷移する。
        """
        now = self._clock() if now is None else now
        pending = self.pending_moves(after_seq)
        if not pending or self.over:
            return
        if now - pending[0]["at"] >= CPU_BACKLOG_DRAW_SEC:
            self.backlog_draw = True
            self._update_over()

    def apply_player_result(self, grid: list[list[int | None]]) -> dict:
        """プレイヤーの設置後の消去・連鎖を反映する。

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
        self,
        col: int,
        rotation: int,
        color: int,
        color2: int | None = None,
    ) -> tuple[bool, list[tuple[int, int]] | None]:
        """プレイヤーの2個組ピースを盤上にロック（着地）させる。

        Args:
col: 組の基準とする列番号。
            rotation: 回転度数（0, 90, 180, 270）。
            color: 1個目のぷよの色（0〜4）。
            color2: 2個目のぷよの色（0〜4）。未指定時は color と同じ。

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
        # 1個目（基準セル）は color、2個目は color2（未指定なら単色）を配置する
        secondary = color2 if color2 is not None else color
        for i, (r, c) in enumerate(cells):
            board.set_cell(r, c, color if i == 0 else secondary)
        return True, cells

    def _compute_landing(
        self, board: Board, piece: Piece
    ) -> list[tuple[int, int]] | None:
        """ピースが落下して静止する位置（セルリスト）を計算する。

        Args:
            board: 対象盤面。
            piece: 落下させるピース（配置前の状態）。

        Returns:
            ロックするセルのリスト。配置不可能なら None。

        Side Effects: なし（盤面を変更しない）。
        """
        offsets = piece.offsets()
        last_row = board.rows - 1
        # 全オフセットが盤内に収まる基本列かをチェック
        for _, dc in offsets:
            place_col = piece.col + dc
            if not 0 <= place_col < board.cols:
                return None

        # 列下ろし：下へ1行下がれる限り落下し、停止点が着地位置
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

    def apply_computer_turn(
        self, color: int, color2: int | None = None, at: float | None = None
    ) -> dict:
        """コンピュータの一手を2個組として適用し、履歴に記録する。

        AIが選んだ列・回転を落下位置へ配置し、落としアニメ用の情報と履歴
        （computer_move_log）を保存する。履歴には当時の両盤面とスコアを
        snapshotとして含め、ポーリング再生で1手ずつ等しく表示できる。

        Args:
color: 1個目のぷよの色（0〜4）。
            color2: 2個目のぷよの色（0〜4）。未指定時は color と同じ。
            at: 処理時の基準時刻。None なら現在時刻を使用。

            Returns:
            dict: コンピュータの処理結果。

        Side Effects: computer_board を変更し、computer_move と
            computer_move_log を更新する。
        """
        now = self._clock() if at is None else at
        secondary = color2 if color2 is not None else color
        next_pair = self.computer_next_pairs(1)[0]
        move = choose_move(
            self.computer_board,
            color,
            color2=secondary,
            difficulty=self.difficulty,
            landing=self._compute_landing,
            next_pair=next_pair,
        )
        piece = Piece(color, row=-1, col=move["col"], rotation=move["rotation"])
        cells = self._compute_landing(self.computer_board, piece)
        if cells is None:
            # 端の残で組が下がらない場合は、盤内に収まる安全な手を探す
            fallback = self._find_safe_move(color)
            if fallback is None:
                # 満杯ならCPU死亡扱い
                self.computer_move = {
                    "col": move["col"],
                    "color": color,
                    "color2": secondary,
                    "rotation": move.get("rotation", 0),
                    "target_row": None,
                }
                self._record_computer_move(now)
                self.computer_dead = True
                self._update_over()
                return {"grid": self.computer_board.grid, "max_chain": 0}
            move, piece, cells = fallback

        col = move["col"]
        rotation = move.get("rotation", 0)
        # 1個目（基準セル）は color、2個目は color2 で配置する
        for i, (r, c) in enumerate(cells):
            self.computer_board.set_cell(r, c, color if i == 0 else secondary)
        target_row = cells[0][0]
        # 落下アニメーション用にコンピュータの手（列・色・回転・着地行）を保持する
        self.computer_move = {
            "col": col,
            "color": color,
            "color2": secondary,
            "rotation": rotation,
            "target_row": target_row,
        }
        result = resolve_chain(self.computer_board.grid)
        self.computer_board.grid = result["grid"]
        self.computer_score += result["score"]
        # 連鎖で発生したおじゃまをプレイヤー盤面へ均等配分する
        self._apply_garbage(self.player_board, result["total_garbage"])
        self._record_computer_move(now)
        self._update_over()
        return result

    def _record_computer_move(self, at: float) -> None:
        """コンピュータの手を履歴(snapshot付き)へ追記し、seqを進める。

        Args:
            at: 手が生起した時刻（monotonic秒）。

        Side Effects: computer_move_log へ1レコード追加し、_computer_seq を進める。
        """
        self._computer_seq += 1
        self.computer_move_log.append(
            {
                "seq": self._computer_seq,
                "at": at,
                "col": self.computer_move["col"],
                "color": self.computer_move["color"],
                "color2": self.computer_move["color2"],
                "rotation": self.computer_move["rotation"],
                "target_row": self.computer_move["target_row"],
                "computer_board": [row[:] for row in self.computer_board.grid],
                "player_board": [row[:] for row in self.player_board.grid],
                "computer_score": self.computer_score,
                "player_score": self.player_score,
            }
        )

    def _find_safe_move(
        self, color: int
    ) -> tuple[dict, Piece, list[tuple[int, int]]] | None:
        """コンピュータの手が下らない場合、盤内に収まる代替の手を返す。

        全列・全回転で落下位置を計算し、配置後の最上部が最も低い手を選ぶ。

        Args:
            color: 配置するぷよの色（piece 生成用）。

        Returns:
            成功時 (move, piece, cells) の3組、全滅なら None。

        Side Effects: なし（盤面を変更しない）。
        """
        best: tuple[int, dict, list[tuple[int, int]]] | None = None
        for c in range(self.computer_board.cols):
            for rot in (0, 90, 180, 270):
                piece = Piece(color, row=-1, col=c, rotation=rot)
                cells = self._compute_landing(self.computer_board, piece)
                if cells is None:
                    continue
                # 配置後の最上部が最も低い（=高く積まれない）手を優先する
                top = min(r for r, _ in cells)
                if best is None or top < best[0]:
                    best = (top, {"col": c, "rotation": rot}, cells)
        if best is None:
            return None
        _, move, cells = best
        piece = Piece(color, row=-1, col=move["col"], rotation=move["rotation"])
        return move, piece, cells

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
                # 溢れる分は積まない（盤面は死亡で終了）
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
        """死亡・backlogドローのフラグに基づきゲーム終了を更新する。

        Side Effects: self.over を設定する。
        """
        self.over = self.backlog_draw or self.player_dead or self.computer_dead

    def result(self) -> str:
        """現在の勝敗結果を返す。

        backlog（CPU手の積み残しが140秒超過）は draw 扱い。
        それ以外は死亡を優先し、両方死亡は draw、片方のみ死亡は生存側の勝ち。
        死亡が無ければスコア比較に降りる。

        Returns:
            str: "win" / "lose" / "draw"。
        """
        if self.backlog_draw:
            return "draw"
        return decide_result(
            self.player_dead,
            self.computer_dead,
            self.player_score,
            self.computer_score,
        )
