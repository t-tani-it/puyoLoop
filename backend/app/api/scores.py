# ---------------------------------------------------------------
# api/scores.py
# Purpose : ハイスコア取得・記録エンドポイントを提供する（Why）
# Spec     : 難易度別のハイスコア一覧・上位取得を提供する（What）
# Assumption: scoresテーブルにスコアが保存されている前提（Assumption）
# I/O      : GET/POST /api/scores（I/O）
# Caution  : 難易度の範囲は config の設定値を参照する（Caution）
# Future工作: 削除・更新API、プレイヤー毎ベストの追加（Future Work）
# ChangeLog: 2026-08-07 初版作成（Change Log）
#            2026-08-10 一覧にプレイヤー名（user.name）をJOINして返却（Change Log）
# ==============================
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..config import CONFIG
from ..db import get_db
from ..models import Score, User
from ..schemas import ScoreCreate, ScoreResponse

router = APIRouter()


# ハイスコア一覧を返す。難易度で絞り込み、スコア降順。
@router.get("/api/scores", response_model=list[ScoreResponse])
def list_scores(
    difficulty: int | None = None, limit: int = 10, db: Session = Depends(get_db)
) -> list[ScoreResponse]:
    """難易度別のハイスコア上位一覧を返す（プレイヤー名を含む）。

    Args:
        difficulty: 絞り込み難易度（1〜5）。省略時は全難易度。
        limit: 最大取得件数。デフォルト10。
        db: DBセッション（DIで注入）。

    Returns:
        list[ScoreResponse]: スコア降順のハイスコア一覧。
            player_name には users.name を設定する。

    Raises:
        HTTPException: difficulty が範囲外の場合に 400 を返す。
    """
    if difficulty is not None and not (
        CONFIG["difficulty_min"] <= difficulty <= CONFIG["difficulty_max"]
    ):
        raise HTTPException(status_code=400, detail="difficulty must be 1-5")

    query = db.query(Score)
    if difficulty is not None:
        query = query.filter(Score.difficulty == difficulty)
    # プレイヤー名を表示できるよう users をJOINして取得する
    rows = (
        query.add_entity(User.name)
        .join(User, User.id == Score.user_id)
        .order_by(Score.score.desc())
        .limit(limit)
        .all()
    )
    return [
        ScoreResponse(
            id=score.id,
            user_id=score.user_id,
            player_name=name,
            difficulty=score.difficulty,
            score=score.score,
            result=score.result,
            played_at=score.played_at,
        )
        for score, name in rows
    ]


# スコアを記録する。
@router.post("/api/scores", response_model=ScoreResponse, status_code=201)
def create_score(payload: ScoreCreate, db: Session = Depends(get_db)) -> ScoreResponse:
    """新しいスコアを記録する。

    Args:
        payload: 記録するスコア情報。
        db: DBセッション（DIで注入）。

    Returns:
        ScoreResponse: 保存されたスコア情報。

    Raises:
        HTTPException: 難易度が範囲外の場合に 400 を返す。
    """
    if not (CONFIG["difficulty_min"] <= payload.difficulty <= CONFIG["difficulty_max"]):
        raise HTTPException(status_code=400, detail="difficulty must be 1-5")

    score = Score(
        user_id=payload.user_id,
        difficulty=payload.difficulty,
        score=payload.score,
        result=payload.result,
    )
    db.add(score)
    db.commit()
    db.refresh(score)
    return score
