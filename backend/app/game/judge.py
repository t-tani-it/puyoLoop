# ---------------------------------------------------------------
# judge.py
# Purpose : 勝敗・ゲーム終了の判定ロジックを管理する（Why）
# Spec     : 盤面が満杯か、ぷよが最上部に届いた場合の終了判定を提供（What）
# Assumption: 最上行(row0) に何か置かれていたら終了とみなす（Assumption）
# I/O      : 判定関数群（I/O）
# Caution  : サーバ側は最終的な勝敗の集計も行う（Caution）
# FutureWork: 時間切れ・おじゃま注入などの判定を追加（Future Work）
# ChangeLog: 2026-08-07 初版作成（Change Log）
# -------------------------------------------------------
from .board import Board


def is_game_over(board: Board) -> bool:
    """盤面の最上部に何かしら置かれている場合にゲームオーバーと判定する。

    Args:
        board: 判定対象の盤面。

    Returns:
        bool: ゲームオーバーなら True。
    """
    return any(not board.is_empty(0, col) for col in range(board.cols))


def decide_result(
    player_dead: bool,
    computer_dead: bool,
    player_score: int,
    computer_score: int,
) -> str:
    """死亡状況とスコアから最終勝敗結果を返す。

    死亡(盤面が最上部まで溢れた)を最優先し、両方死亡なら draw、
    片側のみ死亡なら生存側の勝ちと判定する。死亡が無ければスコア比較に降りる。

    Args:
        player_dead: プレイヤー盤面が死亡しているか。
        computer_dead: コンピュータ盤面が死亡しているか。
        player_score: プレイヤーの得点。
        computer_score: コンピュータの得点。

    Returns:
        str: "win" / "lose" / "draw"。
    """
    if player_dead and computer_dead:
        return "draw"
    if player_dead:
        return "lose"
    if computer_dead:
        return "win"
    if player_score > computer_score:
        return "win"
    if player_score < computer_score:
        return "lose"
    return "draw"


def column_raises_above_top(board: Board, col: int, add: int) -> bool:
    """指定列へ add 個を積むと最上部を超えて溢れるかを判定する。

    Args:
        board: 判定対象の盤面。
        col: 対象列。
        add: 追加するおじゃまの個数。

    Returns:
        bool: 溢れる(死亡)なら True。
    """
    return board.column_height(col) + add > board.rows
