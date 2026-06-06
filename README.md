# Link → MP3 Telegram Bot

Send the bot a link and it replies with an MP3. Powered by `yt-dlp` + `ffmpeg`,
so it works with YouTube, SoundCloud, Bandcamp, Vimeo, direct media URLs, and
~1000 other sites.

## Setup

1. **Get a bot token** — message [@BotFather](https://t.me/BotFather) on Telegram,
   send `/newbot`, follow the prompts, and copy the token it gives you.

2. **Install dependencies** (ffmpeg is already on your PATH):

   ```powershell
   pip install -r requirements.txt
   ```

3. **Set the token and run:**

   ```powershell
   $env:BOT_TOKEN = "123456:ABC-your-token-here"
   python bot.py
   ```

   To set it permanently for your user account:

   ```powershell
   setx BOT_TOKEN "123456:ABC-your-token-here"
   ```

   (Restart the terminal after `setx`, then just `python bot.py`.)

## Usage

In Telegram, open a chat with your bot and:

- `/start` — show help
- Send any link — get back an MP3

## Notes

- Telegram caps **bot** uploads at **50 MB**. Longer tracks may exceed this; the
  bot tells you when a file is too big.
- Playlists are ignored — only the single linked item is downloaded.
- Audio is encoded to MP3 at 192 kbps.
