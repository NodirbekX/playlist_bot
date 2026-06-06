# Container image for the link -> MP3 Telegram bot.
FROM python:3.11-slim

# ffmpeg is required by yt-dlp to extract/convert audio to MP3.
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY bot.py .

# -u = unbuffered, so logs show up immediately in `fly logs`.
CMD ["python", "-u", "bot.py"]
