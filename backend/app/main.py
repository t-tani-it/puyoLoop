# ---------------------------------------------------------------
# main.py
# Purpose : FastAPI アプリケーションのエントリポイント（Why）
# Spec     : ルーターを登録し、アプリ起動時にDBテーブルを自動作成する（What）
# Assumption: ルーターは api/ 配下の health, scores, game を使用する（Assumption）
# I/O      : FastAPI アプリケーションインスタンス（I/O）
# Caution  : DB テーブル生成は開発用の簡易実装（本番ではmigration推奨）（Caution）
# Future工作: CORS、静的ファイル配信、エラーハンドリングを追加（Future Work)
# ChangeLog: 2026-08-07 初版作成（Change Log)
#            2026-08-07 ルートを静的ファイル（index.html）配信へ変更（Change Log)
# ==============================
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .api import game, health, scores, users
from .config import CONFIG, get_static_dir
from .db import Base, engine

# アプリ起動時にテーブルを自動作成する（骨格段階の簡易実装）
Base.metadata.create_all(bind=engine)

# FastAPIアプリケーション生成。タイトルは設定値を参照する。
app = FastAPI(title=CONFIG["app_name"], version="0.1.0")

# CORS設定（フロント開発時に許容するオリジンを追加可能）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 骨格段階は全許可（本番では絞る）
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ルーターを登録する（/api/** を先に登録し、静的配信と競合しないようにする）
app.include_router(health.router)
app.include_router(game.router)
app.include_router(scores.router)
app.include_router(users.router)

# フロントエンドの静的ファイルを配信する（単一オリジン運用）
# /static で frontend/static 配下をそのまま配信する（従来パス互換）
app.mount("/static", StaticFiles(directory=get_static_dir()), name="static")

# ルート配信：index.html・css/js も相対パス（/css/**, /js/**）で解決できるよう
# frontend/static を "/" にマウントする。html=True により / は index.html を返す。
app.mount("/", StaticFiles(directory=get_static_dir(), html=True), name="frontend")
