# ---------------------------------------------------------------
# api/game.py
# Purpose : 対戦ゲームの開始・一手・状態取得 API を提供する（Why）
# Spec     : Game クラスをメモリ上で管理し、状態と未達CPU手を JSON で返す（What）
# Assumption: 1ゲームは1セッションで完結（永続化は次フェーズ）（Assumption）
# I/O      : POST /api/game/start, /api/game/{id}/move, GET /api/game/{id}（I/O）
# Caution  : メモリ保持のためサーバ再起動でゲームは消える（Caution）
# Caution  : CPUはクロック駆動で自走する。GET/move の両端点が advance_cpu を呼ぶ
# FutureWork: DB永続化・WebSocket によるリアルタイム対戦（Future Work）
# ChangeLog: 2026-08-07 初版作成（Change Log）
#            2026-08-08 CPU手を move から分離し、クロック駆動の同時進行に対応
# ---------------------------------------------------------------
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..db import get_db
from ..game.game import Game
from ..schemas import (
    ComputerMoveResponse,
    GameMoveRequest,
    GameResponse,
    GameStartRequest,
)

router = APIRouter()

# 進行中ゲームを保持するインメモリストア（game_id -> Game）
# 本番ではセッション/DBへ移行する
ACTIVE_GAMES: dict[int, Game] = {}
_NEXT_ID: int = 1


@router.post("/api/game/start", response_model=GameResponse)
def start_game(
    payload: GameStartRequest, db: Session = Depends(get_db)
) -> GameResponse:
    """新しい対戦を開始する。

    Args:
        payload: 開始リクエスト（難易度を含む）。
        db: DBセッション（難易度のバリデーション用）。

    Returns:
        GameResponse: 初期状態の盤面。
    """
    global _NEXT_ID
    game_id = _NEXT_ID
    _NEXT_ID += 1
    game = Game(difficulty=payload.difficulty)
    ACTIVE_GAMES[game_id] = game
    return _to_response(game_id, game, after_seq=0)


@router.get("/api/game/{game_id}", response_model=GameResponse)
def get_game(
    game_id: int, after_seq: int = Query(default=0, ge=0)
) -> GameResponse:
    """指定ゲームの現在の状態と、未達のCPU手を返す。

    クロック駆動のコンピュータを1ポーリングあたりに進め、クライアントが
    未受領(seq > after_seq)のCPU手を一覧で返す。クライアントはこの情報で
    1手ずつ落下アニメを再現する。

    Args:
        game_id: ゲームID。
        after_seq: クライアントが最後に受領したCPU手の seq（未達抽出用）。

    Returns:
        GameResponse: 現在の盤面・スコアと未達CPU手一覧。

    Raises:
        HTTPException: ゲームが存在しない場合 404。
    """
    game = ACTIVE_GAMES.get(game_id)
    if game is None:
        raise HTTPException(status_code=404, detail="game not found")
    game.advance_cpu()
    game.check_backlog_draw(after_seq)
    return _to_response(game_id, game, after_seq=after_seq)


@router.post("/api/game/{game_id}/move", response_model=GameResponse)
def move_game(
    game_id: int,
    payload: GameMoveRequest,
    db: Session = Depends(get_db),
    after_seq: int = Query(default=0, ge=0),
) -> GameResponse:
    """プレイヤーの一手を適用する。CPUはクロックで自動進行する。

    Args:
        game_id: ゲームID。
        payload: プレイヤーの一手情報。
        db: DBセッション（ゲーム終了時のスコア保存用）。
        after_seq: クライアントが最後に受領したCPU手の seq。

    Returns:
        GameResponse: 適用後の状態と未達CPU手一覧。

    Raises:
        HTTPException: ゲームが存在しない場合 404。
    """
    game = ACTIVE_GAMES.get(game_id)
    if game is None:
        raise HTTPException(status_code=404, detail="game not found")

    # クロック駆動のCPU進行（ポーリング・プレイヤー手の双方から呼ぶ）
    game.advance_cpu()
    game.check_backlog_draw(after_seq)

    # プレイヤーの2個組ピースを配置する（プレイヤーカーソルの現在組を使用）
    if not game.over:
        pair = game.current_pair()
        target_col = payload.col
        if not 0 <= target_col < game.player_board.cols:
            raise HTTPException(status_code=400, detail="invalid column")
        lockable, _cells = game.lock_player_piece(
            target_col, payload.rotation, pair[0], pair[1]
        )
        if not lockable:
            # 配置不可能＝敗北
            game.player_dead = True
            game.over = True
            return _to_response(game_id, game, after_seq=after_seq)
        game.apply_player_result(game.player_board.grid)
        # プレイヤーの使用組を消費する（CPUカーソルには影響しない）
        game.advance_queue()

    return _to_response(game_id, game, after_seq=after_seq)


def _to_response(
    game_id: int, game: Game, after_seq: int = 0
) -> GameResponse:
    """Game オブジェクトからレスポンスを作成する。

    Args:
        game_id: ゲームID。
        game: 変換対象のゲーム。
        after_seq: クライアントが最後に受領したCPU手の。

    Returns:
        GameResponse: APIレスポンス形状。
    """

    def _pair_dict(pair: tuple[int, int]) -> dict[str, int]:
        """色ペア (color, color2) をレスポンス用 dict へ変換する。"""
        return {"color": pair[0], "color2": pair[1]}

    # 現在組と次の2組（NEXT表示用）をプレイヤー/CPUそれぞれのカーソルから取得する
    player_piece = _pair_dict(game.current_pair())
    player_next = [_pair_dict(p) for p in game.player_next_pairs(2)]
    computer_next = [_pair_dict(p) for p in game.computer_next_pairs(2)]

    # 未達のCPU手のみ、1手ずつ再生できるsnapshot（盤面・スコア）付きで返す
    computer_moves = [
        ComputerMoveResponse(
            seq=m["seq"],
            col=m["col"],
            color=m["color"],
            color2=m["color2"],
            rotation=m["rotation"],
            target_row=m["target_row"],
            computer_board=m["computer_board"],
            player_board=m["player_board"],
            computer_score=m["computer_score"],
            player_score=m["player_score"],
        )
        for m in game.pending_moves(after_seq)
    ]

    return GameResponse(
        game_id=game_id,
        player_board=game.player_board.grid,
        computer_board=game.computer_board.grid,
        player_score=game.player_score,
        computer_score=game.computer_score,
        over=game.over,
        result=game.result() if game.over else None,
        computer_move=game.computer_move,
        computer_moves=computer_moves,
        player_piece=player_piece,
        player_next=player_next,
        computer_next=computer_next,
    )
