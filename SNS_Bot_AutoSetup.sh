#!/bin/bash
# ==============================================================================
# SNS Discord Bot - Claude Code 構築用ワンライナースクリプト
# ==============================================================================

# 1. プロジェクトディレクトリの作成と移動
WORK_DIR="/Users/apple/【Claude_Code_Output】/2026-08_SNS_Discord_Bot"
mkdir -p "$WORK_DIR"
cd "$WORK_DIR" || exit

echo "ディレクトリを作成・移動しました: $WORK_DIR"
echo "※ 実行前に必ず『AI_SNS情報源マスターリスト_2026-08.pdf』を上記フォルダ内に手動で配置してください。"
echo "配置が完了したら、以下のコマンドを実行してください："
echo ""
echo 'claude -w -p "日本のSNS運用・アフィリエイト市場向けに、『AI_SNS情報源マスターリスト_2026-08.pdf』からテキストを抽出し、Discord(Webhook: https://discord.com/api/webhooks/1534616140444209348/68U08QUOxTVW4N9L3TKMe6cGv_j2VA0yIQX4REOsgYyv-Q3hAM9SPPvNrPP0edS8QCpO)へ送信するPythonスクリプト、requirements.txt、および毎日午前9時に実行するGitHub Actionsの .github/workflows/main.yml をすべて作成してください。" --dangerously-skip-permissions'
