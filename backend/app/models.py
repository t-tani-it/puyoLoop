# ---------------------------------------------------------------
# models.py
# Purpose : DB テーブル(users/computers/scores)のORM定義を管理する（Why）
# Spec     : ゲームのハイスコア・ユーザー・コンピュータ情報を保持する（What）
# Assumption: SQLAlchemy 2.0 スタイルのMappedを使用する（Assumption）
# I/O      : user / computer / score のテーブルモデル（I/O）
# Caution  : 型ヒントは Optional/List を正しく用いる（Caution）
# Future工作: リレーション定義を追加して集計を容易化する（Future Work）
# ChangeLog: 2026-08-07 初版作成（Change Log）
# ==============================
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


class User(Base):
    """プレイヤーを表現するテーブル。

    プレイヤー名（name）は一意で、本人のハイスコア識別に使う。
    """

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )


class Computer(Base):
    """コンピュータ（対戦相手AI）を表現するテーブル。

    難易度（difficulty）は1〜5 を取る。
    """

    __tablename__ = "computers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    difficulty: Mapped[int] = mapped_column(Integer, nullable=False)
    level_name: Mapped[str] = mapped_column(String(30), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )


class Score(Base):
    """ハイスコアを表現するテーブル。

    プレイヤー(user_id)・難易度(difficulty)・得点(score)・結果(result) を保持する。
    """

    __tablename__ = "scores"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=False, index=True
    )
    difficulty: Mapped[int] = mapped_column(Integer, nullable=False)
    score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    result: Mapped[str] = mapped_column(String(10), nullable=False, default="lose")
    played_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
