# ---------------------------------------------------------------
# api/users.py
# Purpose : ユーザー（プレイヤー）管理のAPIを提供する（Why）
# Spec     : ユーザーの作成・一覧取得を提供する（What）
# Assumption: users テーブルを利用する（Assumption）
# I/O      : GET /api/users, POST /api/users（I/O）
# Caution  : 名前は一意（既存時は 409）（Caution）
# FutureWork: パスワード・認証を追加（Future Work）
# ChangeLog: 2026-08-07 初版作成（Change Log）
# ---------------------------------------------------------------
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import User
from ..schemas import UserCreate, UserResponse

router = APIRouter()


@router.get("/api/users", response_model=list[UserResponse])
def list_users(db: Session = Depends(get_db)) -> list[UserResponse]:
    """登録済みユーザー一覧を返す。

    Args:
        db: DBセッション。

    Returns:
        list[UserResponse]: ユーザー一覧。
    """
    return db.query(User).all()


@router.post("/api/users", response_model=UserResponse, status_code=201)
def create_user(payload: UserCreate, db: Session = Depends(get_db)) -> UserResponse:
    """新しいユーザーを作成する。

    Args:
        payload: 作成リクエスト。
        db: DBセッション。

    Returns:
        UserResponse: 作成されたユーザー。

    Raises:
        HTTPException: 名前が重複する場合 409 を返す。
    """
    user = User(name=payload.name)
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="name already exists") from exc
    db.refresh(user)
    return user
