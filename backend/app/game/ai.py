# ---------------------------------------------------------------
# ai.py
# Purpose : コンピュータ（対戦相手AI）の自動プレイ決定を管理する（Why）
# Spec     : 全列×全回転の着地候補を列挙し、配置後の盤面平坦度で評価して
#            次の落下列・回転を選択する（What）
# Assumption: 着地判定は game.py と同じアルゴリズム（_compute_landing）を
#             共有し、選んだ手が必ず実際に配置できる（Assumption）
# I/O      : choose_move() が次手の (col, rotation) を返す（I/O）
# Caution  : 難易度によりランダム要素を含める（Caution）
#           着地判定がゲーム実装と食い違うとフォールバック積み（単列縦積み）
#           が再発するため、更新時は両者を必ず一致させること（Caution）
# FutureWork: 連鎖予測（同色連結・連鎖形成を狙う評価）へ拡張（Future Work）
# ChangeLog: 2026-08-07 初版作成（Change Log）
#            2026-08-10 配置シミュレーションと平坦度評価へ刷新（Change Log）
# ---------------------------------------------------------------
import random

from .board import Board
from .piece import Piece

# ---- 設定値 ----
# 準最良手の許容ばらつき（ベスト手の spread に対する揺らぎ幅）
_NEAR_OPTIMAL_SPREAD: int = 2
# 上端一歩手前（rows-2）へ届く手の自滅ペナルティ
_OVERFLOW_PENALTY: int = 100
# 低難易度で準最良手からランダム選択する確率
_RANDOM_PROBABILITY: float = 0.3


def _compute_landing(
    board: Board, piece: Piece
) -> list[tuple[int, int]] | None:
    """ピースが落下して静止する位置（セルリスト）を計算する。

    game.py の Game._compute_landing と同一アルゴリズムである。
    AI は盤面を変更せずに「実際に配置できる候補」を列挙するために使う。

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
    if any(r < 0 or r >= board.rows for r, _ in cells):
        return None
    return cells


def _resulting_heights(
    board: Board, cells: list[tuple[int, int]]
) -> list[int]:
    """指定セルを配置した後の各列高さを返す。

    出力評価のためだけに盤面コピーへ配置し、列高さを計測する。

    Args:
        board: 現在の盤面。
        cells: 配置するセルリスト。

    Returns:
        list[int]: 配置後の列ごとの高さ。

    Side Effects: なし（コピー盤面のみ変更）。
    """
    simulated = Board(rows=board.rows, cols=board.cols)
    simulated.grid = [row[:] for row in board.grid]
    for r, c in cells:
        simulated.set_cell(r, c, 1)
    return [simulated.column_height(c) for c in range(simulated.cols)]


def choose_move(
    board: Board,
    color: int,
    rotation: int = 0,
    difficulty: int = 3,
    landing=_compute_landing,
) -> dict:
    """次に配置する列と回転を決定する。

    全列×全回転(0/90/180/270)の着地候補を列挙し、配置後の列高さの
    ばらつき（max−min）が最小になる手を選ぶ。ばらつきが同じなら
    最大高さが低い手を優先し、上端一歩手前へ届く手は自滅ペナルティで
    不利化する。これにより「単列縦積み」を防ぎ均等に積む。

    難易度が低いほど、ベスト手の近傍（許容ばらつき以内）から
    ランダムに選ぶことで初心者向けの揺らぎを持たせる。

    Args:
        board: 現在の盤面。
        color: 配置するぷよの色。
        rotation: 基本回転（後方互換用。全回転を試すため未使用）。
        difficulty: 難易度（1〜5）。大きいほど賢い選択。
        landing: 着地位置計算用のコールバック。既定は本モジュールの
            _compute_landing。

    Returns:
        dict: {"col": int, "rotation": int} の決定結果。
            配置可能な手が無い場合は、最も低い列の手を安全網として返す。

    Side Effects: なし（盤面を変更しない）。
    """
    candidates: list[tuple[tuple[int, int, int], dict]] = []
    for c in range(board.cols):
        for rot in (0, 90, 180, 270):
            piece = Piece(color, row=-1, col=c, rotation=rot)
            cells = landing(board, piece)
            if cells is None:
                # 配置不可能な候補は除外（フォールバック積みを起こさない）
                continue
            heights = _resulting_heights(board, cells)
            spread = max(heights) - min(heights)
            max_height = max(heights)
            # 上端一歩手前（rows-2）まで届く手は自滅リスクとして大幅に不利化
            if max_height >= board.rows - 2:
                max_height += _OVERFLOW_PENALTY
            # 主評価：ばらつき最小 → 最大高さ低い → 左列優先（決定論的）
            score = (spread, max_height, c)
            candidates.append((score, {"col": c, "rotation": rot}))

    if not candidates:
        # 全滅直前の安全網：最も低い列へ置く（既存挙動を維持）
        heights = [board.column_height(c) for c in range(board.cols)]
        best_col = heights.index(min(heights))
        return {"col": best_col, "rotation": rotation}

    candidates.sort(key=lambda item: item[0])
    best_score, best_move = candidates[0]

    # 難易度が低いほど、ベスト手の近傍からランダムに選んで揺らがせる
    randomness = max(0, 5 - difficulty)
    if randomness > 0 and random.random() < _RANDOM_PROBABILITY:
        near = [
            move for score, move in candidates
            if score[0] <= best_score[0] + _NEAR_OPTIMAL_SPREAD
        ]
        return random.choice(near)
    return best_move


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
