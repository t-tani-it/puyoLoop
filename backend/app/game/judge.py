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
    """盤面の最上行にぷよがある場合にゲームオーバーと判定する。

    Args:
        board: 判定対象の盤面。

    Returns:
        bool: ゲームオーバーなら True。
    """
    return any(not board.is_empty(0, col) for col in range(board.cols))


def decide_result(player_score: int, computer_score: int) -> str:
    """プレイヤーとコンピュータのスコアから勝敗結果を返す。

    Args:
        player_score: プレイヤーの得点。
        computer_score: コンピュータの得点。

    Returns:
        str: "win" / "lose" / "draw"。
    """
    if player_score > computer_score:
        return "win"
    if player_score < computer_score:
        return "lose"
    return "draw"
