# ---------------------------------------------------------------
# Dockerfile
# 目的: frontend の静的ファイル配信コンテナを定義する（Why）
# 仕様: nginx で static/ 配下を配信する（What）
# 前提: ビルドコンテキストは frontend/ 直下（Assumption）
# I/O : 配信イメージ（I/O）
# 注意: 公開情報を含めないこと（Caution）
# 将来: ビルド工程の追加と静的生成を検討（Future Work）
# 変更: 2026-08-07 初版作成（Change Log）
==================================================================
FROM nginx:1.27

WORKDIR /usr/share/nginx/html

COPY static ./static

COPY nginx.conf /etc/nginx/nginx.conf

EXPOSE 80