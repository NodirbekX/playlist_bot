import asyncio
import logging
import os
import re
import tempfile
import uuid
from pathlib import Path

import yt_dlp
from dotenv import load_dotenv
from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# Telegram bots can upload files up to 50 MB.
TELEGRAM_UPLOAD_LIMIT = 50 * 1024 * 1024

URL_RE = re.compile(r"https?://\S+")


def extract_url(text: str) -> str | None:
    """Return the first http(s) URL found in a message, or None."""
    if not text:
        return None
    match = URL_RE.search(text)
    return match.group(0) if match else None


def download_mp3(url: str, out_dir: Path) -> tuple[Path, dict]:
    """
    Download the best audio from `url` and convert it to MP3.

    Returns (path_to_mp3, info_dict). Raises on failure.
    Runs synchronously; call it from a worker thread.
    """
    out_template = str(out_dir / f"{uuid.uuid4().hex}.%(ext)s")
    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": out_template,
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }
        ],
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)

    # The post-processor rewrites the extension to .mp3.
    mp3_files = list(out_dir.glob("*.mp3"))
    if not mp3_files:
        raise RuntimeError("No MP3 file was produced.")
    return mp3_files[0], info


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "🎵 Send me a link and I'll send back an MP3.\n\n"
        "Works with YouTube, SoundCloud, Bandcamp, and most media sites.\n"
        "Note: Telegram caps bot uploads at 50 MB."
    )


async def handle_link(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    url = extract_url(update.message.text)
    if not url:
        await update.message.reply_text("Please send me a valid http(s) link.")
        return

    status = await update.message.reply_text("⏳ Downloading…")
    chat_id = update.effective_chat.id

    with tempfile.TemporaryDirectory() as tmp:
        out_dir = Path(tmp)
        try:
            await context.bot.send_chat_action(chat_id, ChatAction.RECORD_VOICE)
            mp3_path, info = await asyncio.to_thread(download_mp3, url, out_dir)
        except Exception as exc:  # noqa: BLE001 - report any failure to the user
            logger.exception("Download failed for %s", url)
            await status.edit_text(f"❌ Couldn't download that link.\n\n{exc}")
            return

        size = mp3_path.stat().st_size
        if size > TELEGRAM_UPLOAD_LIMIT:
            mb = size / (1024 * 1024)
            await status.edit_text(
                f"❌ The MP3 is {mb:.1f} MB, over Telegram's 50 MB bot limit."
            )
            return

        title = info.get("title") or mp3_path.stem
        performer = info.get("uploader") or info.get("artist")
        duration = info.get("duration")

        await status.edit_text("📤 Uploading…")
        await context.bot.send_chat_action(chat_id, ChatAction.UPLOAD_VOICE)
        try:
            with mp3_path.open("rb") as audio:
                await context.bot.send_audio(
                    chat_id=chat_id,
                    audio=audio,
                    title=title,
                    performer=performer,
                    duration=int(duration) if duration else None,
                    filename=f"{title}.mp3",
                    read_timeout=120,
                    write_timeout=120,
                )
            await status.delete()
        except Exception as exc:  # noqa: BLE001
            logger.exception("Upload failed for %s", url)
            await status.edit_text(f"❌ Couldn't send the file.\n\n{exc}")

def main() -> None:
    load_dotenv()
    token = os.environ.get("BOT_TOKEN")
    if not token:
        raise SystemExit(
            "Set the BOT_TOKEN environment variable to your bot token from @BotFather."
        )

    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_link))

    logger.info("Bot is running. Press Ctrl+C to stop.")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
