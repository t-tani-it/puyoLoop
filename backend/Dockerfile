# ---------------------------------------------------------------
# Dockerfile
# Purpose: backend のコンテナイメージを定義する（Why)
# Spec   : Python 3.11 上で FastAPI アプリを起動する（What）
# Assumption: app/ はビルドコンテキストの backend/ 直下に配置する（Assumption）
# I/O    : コンテナイメージ（I/O）
# Caution: 公開非情報を含めないこと／シークレット依存を避けること（Caution）#
# FutureWork: マルチステージビルド・非root化（Future Work）
# ChangeLog: 2026-08-07 初版作成（Change Log）
==================================================================
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]