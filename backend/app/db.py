# ---------------------------------------------------------------
# db.py
# Purpose : SQLAlchemy のエンジンとセッションを一元管理する（Why）
# Spec     : 各APIからの 共通の DB接続基盤を提供する（What）
# Assumption: SQLite を使用する。設定値は config.py を参照（Assumption）
# I/O      : SQLAlchemy engine / SessionLocal / Base（I/O）
# Caution  : グローバルエンジンは生成済みと仮定する（Caution）
# Future工作: マイグレーション用にAlembic導入を検討（Future Work）
# ChangeLog: 2026-08-07 初版作成（Change Log）
# ==============================
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from .config import CONFIG

# SQLite 用のエンジンを生成する（check_same_thread=False はFastAPIの
# マルチスレッドからの利用を許容するため）
engine = create_engine(
    CONFIG["database_url"],
    connect_args={"check_same_thread": False},
)

# セッション生成用のファクトリ（各エンドポイントで利用する）
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# ORMモデルの基底クラス（models.py が継承する）
Base = declarative_base()


def get_db():
    """リクエスト毎に DB セッションを提供する依存関数。

    FastAPI の Depends で使用する。リクエスト終了時に必ずセッションを
    クローズし、接続リークを防ぐ。

    Yields:
        Session: SQLAlchemy のセッションオブジェクト。
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
