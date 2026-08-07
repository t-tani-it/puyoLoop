# ---------------------------------------------------------------
# api/health.py
# Purpose : ヘルスチェックエンドポイントを提供する（Why）
# Spec     : アプリが起動しているかを返す（What）
# Assumption: 認証不要（# 現在骨格のため簡易）（Assumption）
# I/O      : GET /api/health → {"status": "ok"}（I/O）
# Caution  : 本番環境ではDB疎通を確認する実装に拡張する（Caution）
# Future工作: バージョン返却等を追加（Future Work）
# ChangeLog: 2026-08-07 初版作成（# Change Log）
# ==============================
from fastapi import APIRouter

router = APIRouter()


# ヘルスチェックエンドポイント。疎通確認に使用する。
@router.get("/api/health")
async def health_check() -> dict:
    """アプリの稼働状態を返す。

    Returns:
        dict: 常に "ok" ステータスを返す辞書。
    """
    return {"status": "ok"}
