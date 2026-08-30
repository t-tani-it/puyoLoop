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
from .logic import DIRECTIONS, resolve_chain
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


def _evaluate_placement(
    board: Board,
    cells: list[tuple[int, int]],
    color: int,
    color2: int,
) -> tuple[int, int, list[int], int]:
    """指定セルへ2色組を配置し、連鎖解決後の評価指標を返す。

    盤面をコピーして2個組を配置し、連鎖を最後まで解決した後の
    最大連鎖数・総おじゃま・各列高さ・連結芽スコアを評価・計測する。
    実際のゲーム実装（game.py の apply_computer_turn）と同じく、
    先頭セルへ color、2番目のセルへ color2 を配置する。

    Args:
        board: 現在の盤面（変更しない）。
        cells: 着地セルリスト。先頭が color、2番目が color2 を配置する。
        color: 1個目のぷよの色（0〜4）。
        color2: 2個目のぷよの色（0〜4）。

    Returns:
        tuple: (最大連鎖数, 総おじゃま, 配置後の列高さリスト, 連結芽スコア)。

    Side Effects: なし（盤面コピーのみ変更し、元の盤面は変更しない）。
    """
    simulated = Board(rows=board.rows, cols=board.cols)
    simulated.grid = [row[:] for row in board.grid]
    for i, (r, c) in enumerate(cells):
        simulated.set_cell(r, c, color if i == 0 else color2)
    result = resolve_chain(simulated.grid)
    simulated.grid = result["grid"]
    heights = [simulated.column_height(c) for c in range(simulated.cols)]
    link = _connection_potential(simulated.grid)
    return result["max_chain"], result["total_garbage"], heights, link


def _connection_potential(grid: list[list[int | None]]) -> int:
    """連鎖後の残留ぷよから、次の連鎖につながる同色の芽を点数化する。

    4つ以上は消去済みのため残存しない。2〜3連結の同色グループが
    多いほど次の手での連鎖準備が整っているとみなし、2連結=+1、
    3連結=+2 として累積する。最後の評価タプルの順位で良さを測る。

    Args:
        grid: 盤面の2次元配列。

    Returns:
        int: 連結芽スコア。

    Side Effects: なし（読み取りのみ）。
    """
    rows = len(grid)
    cols = len(grid[0])
    visited: set[tuple[int, int]] = set()
    score = 0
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
            size = len(group)
            if 2 <= size <= 3:
                score += size - 1
    return score


def _build_score(
    chain: int,
    garbage: int,
    spread: int,
    max_height: int,
    link: int,
    col: int,
    difficulty: int,
) -> tuple[int, ...]:
    """難易度別の優先順位で評価タプルを組み立てる（小さいほど良い）。

    連鎖数・おじゃま・連結芽は「多いほど良い」ため負数で返し、
    昇順ソートで優位に立たせる。難易度が高いほど連鎖を重視し、
    低いほど平坦性（ばらつき・最大高さ）を優先する。

    Args:
        chain: 配置後の最大連鎖数。
        garbage: 配置後に発生する総おじゃま。
        spread: 配置後の列高さのばらつき（max−min）。
        max_height: 配置後の最大列高さ。
        link: 連鎖後の連結芽スコア。
        col: 配置列（決定論のための最終キー）。
        difficulty: 難易度（1〜5）。

    Returns:
        tuple: 比較用スコア。
    """
    neg_chain = -chain
    neg_garbage = -garbage
    neg_link = -link
    if difficulty >= 4:
        return (neg_chain, neg_garbage, spread, max_height, neg_link, col)
    if difficulty == 3:
        return (spread, neg_chain, max_height, neg_garbage, neg_link, col)
    return (spread, max_height, neg_chain, neg_garbage, neg_link, col)


def choose_move(
    board: Board,
    color: int,
    color2: int | None = None,
    rotation: int = 0,
    difficulty: int = 3,
    landing=_compute_landing,
) -> dict:
    """次に配置する列と回転を決定する。

    全列×全回転(0/90/180/270)の着地候補を列挙し、2色組を配置した後の
    連鎖結果（連鎖数・おじゃま）と盤面形状（ばらつき・最大高さ・連結芽）
    で評価して手を選ぶ。連鎖を狙いつつも平坦性を保ち、単列縦積みは防ぐ。

    難易度が低いほど、ベスト手の近傍（許容ばらつき以内）から
    ランダムに選ぶことで初心者向けの揺らぎを持たせる。

    Args:
        board: 現在の盤面。
        color: 1個目のぷよの色（0〜4）。
        color2: 2個目のぷよの色（0〜4）。未指定時は color と同じ。
        rotation: 基本回転（後方互換用。全回転を試すため未使用）。
        difficulty: 難易度（1〜5）。大きいほど賢い選択。
        landing: 着地位置計算用のコールバック。既定は本モジュールの
            _compute_landing。

    Returns:
        dict: {"col": int, "rotation": int} の決定結果。
            配置可能な手が無い場合は、最も低い列の手を安全網として返す。

    Side Effects: なし（盤面を変更しない）。
    """
    secondary = color2 if color2 is not None else color
    candidates: list[tuple[tuple[int, ...], int, dict]] = []
    for c in range(board.cols):
        for rot in (0, 90, 180, 270):
            piece = Piece(color, row=-1, col=c, rotation=rot)
            cells = landing(board, piece)
            if cells is None:
                # 配置不可能な候補は除外（フォールバック積みを起こさない）
                continue
            chain, garbage, heights, link = _evaluate_placement(
                board, cells, color, secondary
            )
            spread = max(heights) - min(heights)
            max_height = max(heights)
            # 上端一歩手前（rows-2）まで届く手は自滅リスクとして大幅に不利化
            if max_height >= board.rows - 2:
                max_height += _OVERFLOW_PENALTY
            score = _build_score(
                chain, garbage, spread, max_height, link, c, difficulty
            )
            candidates.append((score, spread, {"col": c, "rotation": rot}))

    if not candidates:
        # 全滅直前の安全網：最も低い列へ置く（既存挙動を維持）
        heights = [board.column_height(c) for c in range(board.cols)]
        best_col = heights.index(min(heights))
        return {"col": best_col, "rotation": rotation}

    candidates.sort(key=lambda item: item[0])
    best_score, best_spread, best_move = candidates[0]

    # 難易度が低いほど、ベスト手の近傍からランダムに選んで揺らがせる
    randomness = max(0, 5 - difficulty)
    if randomness > 0 and random.random() < _RANDOM_PROBABILITY:
        near = [
            move for score, spread, move in candidates
            if spread <= best_spread + _NEAR_OPTIMAL_SPREAD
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
