import os
from pathlib import Path

# ---------------------------------------------------------------
# config.py
# Purpose : アプリ全体の設定値を一元管理する（Why）
# Spec     : DB接続情報やゲーム実行時の既定値を集約する（What）
# Assumption: SQLiteを使用する。環境変数で上書き可能とする（Assumption）
# I/O      : 設定値を保持する Module（I/O）
# Caution  : ローカルパス・シークレットを直接記述しないこと（Caution）
# FutureWork: DATABASE_URL を環境別に切り替える（Future Work）
# ChangeLog : 2026-08-07 初版作成（Change Log）
# ---------------------------------------------------------------


def get_database_url() -> str:
    """アプリが使用する SQLite の接続文字列を返す。

    環境変数 DATABASE_URL が未設定の場合、backend/ 配下の
    puyoloop.db を使用する。テスト時は pytest 側でメモリDBを指定する。

    Returns:
        SQLAlchemy 形式のデータベース接続文字列。
    """
    env_url: str = os.getenv("DATABASE_URL", "")
    if env_url:
        return env_url
    db_path: Path = Path(__file__).resolve().parent.parent / "puyoloop.db"
    return f"sqlite:///{db_path}"


def get_static_dir() -> str:
    """フロントエンドの静的ファイルディレクトリの絶対パスを返す。

    FastAPI の StaticFiles で frontend/static を配信するために使用する。
    backend/app/config.py から相対で frontend/static に到達する。

    Returns:
        str: frontend/static の絶対パス（文字列）。
    """
    frontend_dir: Path = (
        Path(__file__).resolve().parent.parent.parent / "frontend" / "static"
    )
    return str(frontend_dir)


# アプリケーション実行設定値
# 難易度の範囲（1〜5）を定義する
CONFIG: dict = {
    "difficulty_min": 1,
    "difficulty_max": 5,
    "database_url": get_database_url(),
    "app_name": "puyoLoop",
}

# ゲームボード設定値（ぷよぷよ風の盤面構成）
# ぷよ色はred/yellow/blue/green/purpleの5色＋おじゃま。盤面は8列x15行。
BOARD_CONFIG: dict = {
    "rows": 15,
    "cols": 8,
    "puyo_colors": 5,
    "visible_rows": 14,
}

# 連鎖数に応じて相手へ送る「おじゃまぷよ」の個数（連鎖1〜7+）
CHAIN_GARBAGE: list[int] = [0, 6, 12, 24, 48, 96, 192, 384]

# 消去スコアの基本値（1ぷよあたりの点数）
SCORE_PER_PUYO: int = 10

# CPUが一手を打つ間隔（ミリ秒）を難易度(1〜5)ごとに定義する（難易度が高いほど速い）
CPU_INTERVAL_MS: dict[int, int] = {
    1: 1400,
    2: 1200,
    3: 1000,
    4: 850,
    5: 700,
}

# クライアントのポーリング遅延がこの秒数に達したら引き分けとする
# （バックグラウンド化・ネットワーク停滞でCPU手の積み残しが極端に大きくなるのを防ぐ）
CPU_BACKLOG_DRAW_SEC: float = 140.0
