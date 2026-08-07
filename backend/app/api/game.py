# ---------------------------------------------------------------
# api/game.py
# Purpose : 対戦ゲームの開始・一手・状態取得 API を提供する（Why）
# Spec     : Game クラスをメモリ上で管理し、状態を JSON で返す（What）
# Assumption: 1ゲームは1セッションで完結（永続化は次フェーズ）（Assumption）
# I/O      : POST /api/game/start, /api/game/{id}/move, GET /api/game/{id}（I/O）
# Caution  : メモリ保持のためサーバ再起動でゲームは消える（Caution）
# FutureWork: DB永続化・WebSocket によるリアルタイム対戦（Future Work）
# ChangeLog: 2026-08-07 初版作成（Change Log）
# -------------------------------------------------------
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..db import get_db
from ..game.game import Game
from ..schemas import GameMoveRequest, GameResponse, GameStartRequest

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
    return _to_response(game_id, game)


@router.get("/api/game/{game_id}", response_model=GameResponse)
def get_game(game_id: int) -> GameResponse:
    """指定ゲームの現在の状態を返す。

    Args:
        game_id: ゲームID。

    Returns:
        GameResponse: 現在の盤面とスコア。

    Raises:
        HTTPException: ゲームが存在しない場合 404。
    """
    game = ACTIVE_GAMES.get(game_id)
    if game is None:
        raise HTTPException(status_code=404, detail="game not found")
    return _to_response(game_id, game)


@router.post("/api/game/{game_id}/move", response_model=GameResponse)
def move_game(
    game_id: int, payload: GameMoveRequest, db: Session = Depends(get_db)
) -> GameResponse:
    """プレイヤーの一手とコンピュータの一手を適用する。

    Args:
        game_id: ゲームID。
        payload: プレイヤーの一手情報。
        db: DBセッション（ゲーム終了時のスコア保存用）。

    Returns:
        GameResponse: 適用後の状態。

    Raises:
        HTTPException: ゲームが存在しない場合 404。
    """
    game = ACTIVE_GAMES.get(game_id)
    if game is None:
        raise HTTPException(status_code=404, detail="game not found")

    # プレイヤーの2個組ピースを配置する（落下・回転適用後）
    target_col = payload.col
    if not 0 <= target_col < game.player_board.cols:
        raise HTTPException(status_code=400, detail="invalid column")
    lockable, _cells = game.lock_player_piece(
        target_col, payload.rotation, payload.color
    )
    if not lockable:
        # 配置不可能＝敗北
        game.player_dead = True
        game.over = True
        return _to_response(game_id, game)

    game.apply_player_result(game.player_board.grid)

    # ゲームが終了していなければコンピュータの手を実行する
    if not game.over:
        game.apply_computer_turn(payload.color)

    return _to_response(game_id, game)


def _to_response(game_id: int, game: Game) -> GameResponse:
    """Game オブジェクトからレスポンスを作成する。

    Args:
        game_id: ゲームID。
        game: 変換対象のゲーム。

    Returns:
        GameResponse: APIレスポンス形状。
    """
    return GameResponse(
        game_id=game_id,
        player_board=game.player_board.grid,
        computer_board=game.computer_board.grid,
        player_score=game.player_score,
        computer_score=game.computer_score,
        over=game.over,
        result=game.result() if game.over else None,
    )
