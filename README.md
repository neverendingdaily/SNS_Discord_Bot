# SNS_Discord_Bot

`AI_SNS情報源マスターリスト_2026-08.pdf` からテキストを抽出し、Discord Webhookへ送信するスクリプトと、
毎日9:00 JSTに自動実行するGitHub Actionsワークフロー。

## セットアップ手順

### 1. PDFを配置
このフォルダ直下に `AI_SNS情報源マスターリスト_2026-08.pdf` を置いてください。
（別名・別パスにする場合は `--pdf` オプションで指定可能）

### 2. ローカルで依存パッケージをインストール
```bash
pip install -r requirements.txt
```

### 3. ローカルでdry-run確認（実送信なし）
```bash
python extract_and_send.py --dry-run
```
送信予定の内容がログに表示されるので、抽出結果に問題ないか確認してください。

### 4. 実際にDiscordへ送信してみる（任意・手動）
```bash
export DISCORD_WEBHOOK_URL="（あなたのWebhook URL）"
python extract_and_send.py
```

### 5. GitHubリポジトリにSecretを登録
GitHubにpushする場合、Webhook URLは**必ず**Secretsに登録し、ソースコードには書かないでください。

- リポジトリの `Settings > Secrets and variables > Actions > Secrets` タブ
- `New repository secret` → Name: `DISCORD_WEBHOOK_URL`、Value: Webhook URL

### 6. 自動スケジュール実行を有効化する
初期状態では、スケジュール実行（毎日9:00 JST）は**dry-run（実送信なし）**で動作します。
ログでの動作確認が済んだら、以下で本番送信を有効化してください。

- リポジトリの `Settings > Secrets and variables > Actions > Variables` タブ
- `New repository variable` → Name: `DRY_RUN`、Value: `false`

手動実行（Actionsタブ → `Run workflow`）の場合は、実行時に `dry_run` を `true`/`false` から選択できます。

## ファイル構成
- `extract_and_send.py` — PDF抽出＋Discord送信本体（`--dry-run`対応）
- `requirements.txt` — 依存パッケージ（pdfplumber, requests）
- `.github/workflows/main.yml` — 毎日9:00 JST実行のGitHub Actions定義
