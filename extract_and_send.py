#!/usr/bin/env python3
"""
AI_SNS情報源マスターリスト PDF抽出 → デイリーブリーフ整形 → Discord Webhook送信スクリプト

日本のSNS運用・アフィリエイト市場向けに、指定PDFからテキストを抽出し、
Gemini APIで「新聞記事形式（デイリーブリーフ）」に整形したうえで
Discord Webhookへ投稿する。整形ルールは daily-brief-prompt.md を参照。

安全設計:
  - Webhook URLはハードコードせず、環境変数 DISCORD_WEBHOOK_URL または
    --webhook-url から取得する（ソースコード・リポジトリに平文で残さない）。
  - GEMINI_API_KEY も同様に .env / 環境変数から取得する（.env.example 参照）。
  - --dry-run 指定時（または環境変数 DRY_RUN=true/1/yes）は実際の送信を行わず、
    整形後の送信予定内容をログ出力するだけに留める（Gemini呼び出しは行う）。

使い方:
  python extract_and_send.py --dry-run                # 整形結果の確認のみ（送信なし）
  DISCORD_WEBHOOK_URL=... python extract_and_send.py   # 実送信
"""

from __future__ import annotations

import argparse
import os
import sys
import textwrap
from pathlib import Path

try:
    import pdfplumber
except ImportError:
    print(
        "[ERROR] pdfplumber がインストールされていません。"
        "`pip install -r requirements.txt` を実行してください。",
        file=sys.stderr,
    )
    sys.exit(1)

try:
    import requests
except ImportError:
    print(
        "[ERROR] requests がインストールされていません。"
        "`pip install -r requirements.txt` を実行してください。",
        file=sys.stderr,
    )
    sys.exit(1)

try:
    from dotenv import load_dotenv
except ImportError:
    print(
        "[ERROR] python-dotenv がインストールされていません。"
        "`pip install -r requirements.txt` を実行してください。",
        file=sys.stderr,
    )
    sys.exit(1)

_BASE_DIR = Path(__file__).resolve().parent
load_dotenv(_BASE_DIR / ".env")

DISCORD_MESSAGE_LIMIT = 2000  # Discordの1メッセージあたりの文字数上限
DEFAULT_PDF_NAME = "AI_SNS情報源マスターリスト_2026-08.pdf"
DAILY_BRIEF_PROMPT_PATH = _BASE_DIR / "daily-brief-prompt.md"


def extract_text_from_pdf(pdf_path: Path) -> str:
    """PDFの全ページからテキストを抽出して結合する。"""
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDFファイルが見つかりません: {pdf_path}")

    texts: list[str] = []
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages, start=1):
            page_text = page.extract_text() or ""
            if page_text.strip():
                texts.append(f"--- Page {i} ---\n{page_text.strip()}")

    full_text = "\n\n".join(texts)
    if not full_text.strip():
        raise ValueError(
            "PDFからテキストを抽出できませんでした（画像のみのPDFの可能性があります）。"
        )
    return full_text


def _load_daily_brief_system_prompt() -> str:
    """daily-brief-prompt.md からシステムプロンプト部分（『## 入力データ』より前）を読み込む。"""
    if not DAILY_BRIEF_PROMPT_PATH.exists():
        raise FileNotFoundError(
            f"デイリーブリーフのフォーマット定義が見つかりません: {DAILY_BRIEF_PROMPT_PATH}"
        )
    raw = DAILY_BRIEF_PROMPT_PATH.read_text(encoding="utf-8")
    marker = "## 入力データ"
    idx = raw.find(marker)
    return raw[:idx].strip() if idx != -1 else raw.strip()


def format_as_daily_brief(text: str) -> str:
    """抽出テキストをGemini APIで『デイリーブリーフ（新聞記事形式）』に整形する。"""
    try:
        from google import genai
        from google.genai import types
    except ImportError:
        raise RuntimeError(
            "google-genai がインストールされていません。"
            "`pip install -r requirements.txt` を実行してください。"
        )

    api_key = os.environ.get("GEMINI_API_KEY", "")
    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY が未設定です。.env に設定してください（.env.example 参照）。"
        )
    model_name = os.environ.get("GEMINI_MODEL", "gemini-2.0-flash")
    system_prompt = _load_daily_brief_system_prompt()

    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model=model_name,
        contents=text,
        config=types.GenerateContentConfig(
            system_instruction=system_prompt,
            max_output_tokens=8192,
        ),
    )
    if not response.text:
        raise RuntimeError("Geminiからの応答が空でした。")
    return response.text


def chunk_text(text: str, limit: int = DISCORD_MESSAGE_LIMIT) -> list[str]:
    """Discordの文字数上限に収まるようテキストを分割する。"""
    chunks: list[str] = []
    for paragraph in text.split("\n\n"):
        wrapped = textwrap.wrap(
            paragraph,
            width=limit - 10,
            break_long_words=True,
            replace_whitespace=False,
        ) or [""]
        for w in wrapped:
            if chunks and len(chunks[-1]) + len(w) + 1 <= limit:
                chunks[-1] += "\n" + w
            else:
                chunks.append(w)
    return chunks


def send_to_discord(chunks: list[str], webhook_url: str, dry_run: bool) -> None:
    """Discord Webhookへチャンクごとに送信する。dry_run時は送信せずログのみ出力。"""
    total = len(chunks)
    for idx, chunk in enumerate(chunks, start=1):
        if dry_run:
            preview = chunk[:200] + ("..." if len(chunk) > 200 else "")
            print(f"[DRY-RUN] ({idx}/{total}) 送信予定メッセージ ({len(chunk)}文字):")
            print(preview)
            print("-" * 40)
            continue

        response = requests.post(webhook_url, json={"content": chunk}, timeout=15)
        if response.status_code not in (200, 204):
            raise RuntimeError(
                f"Discordへの送信に失敗しました ({idx}/{total}): "
                f"status={response.status_code} body={response.text}"
            )
        print(f"[SENT] ({idx}/{total}) {len(chunk)}文字を送信しました。")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--pdf",
        type=Path,
        default=Path(__file__).parent / DEFAULT_PDF_NAME,
        help=f"抽出対象のPDFパス（デフォルト: {DEFAULT_PDF_NAME}）",
    )
    parser.add_argument(
        "--webhook-url",
        type=str,
        default=os.environ.get("DISCORD_WEBHOOK_URL", ""),
        help="Discord Webhook URL（未指定時は環境変数 DISCORD_WEBHOOK_URL を使用）",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        default=os.environ.get("DRY_RUN", "").lower() in ("1", "true", "yes"),
        help="実際には送信せず、送信予定の内容をログ出力のみ行う",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    if not args.dry_run and not args.webhook_url:
        print(
            "[ERROR] Webhook URLが指定されていません。"
            "--dry-run を付けるか、環境変数 DISCORD_WEBHOOK_URL を設定してください。",
            file=sys.stderr,
        )
        return 1

    try:
        text = extract_text_from_pdf(args.pdf)
    except (FileNotFoundError, ValueError) as e:
        print(f"[ERROR] {e}", file=sys.stderr)
        return 1
    print(f"[INFO] PDFから{len(text)}文字を抽出しました。")

    print("[INFO] Gemini APIでデイリーブリーフ形式に整形中...")
    try:
        formatted_text = format_as_daily_brief(text)
    except (FileNotFoundError, RuntimeError) as e:
        print(f"[ERROR] {e}", file=sys.stderr)
        return 1

    chunks = chunk_text(formatted_text)
    print(f"[INFO] 整形後テキストを{len(chunks)}件のメッセージに分割しました。")
    if args.dry_run:
        print("[INFO] dry-runモードのため、実際の送信は行いません。")

    try:
        send_to_discord(chunks, args.webhook_url, args.dry_run)
    except RuntimeError as e:
        print(f"[ERROR] {e}", file=sys.stderr)
        return 1

    print("[DONE] 処理が完了しました。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
