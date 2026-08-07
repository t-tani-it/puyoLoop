# ---------------------------------------------------------------
# conftest.py
# Purpose : pytest 実行時の共通設定とパス解決を行う（Why）
# Spec     : backend ディレクトリをsys.pathに追加し、app を import 可能にする（What）
# Assumption: pytest で import 問題を回避するために記述する（Assumption）
# I/O      : なし（pytest の設定専用）（I/O）
# Caution  : 公開情報を含めないこと（Caution）
# Future工作: 共有フィクスチャ（DBセッション等）をここに集約する（Future Work）
# ChangeLog: 2026-08-07 初版作成（# Change Log）
# ==============================
import sys
from pathlib import Path

# backend ディレクトリ（pytest 実行時のカレント）を import パスに追加する
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
