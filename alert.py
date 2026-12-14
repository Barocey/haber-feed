"""Says once, between 07:10 and 07:40, that the morning message is late: to the channel and, with the reason, to the owner."""
import os
from datetime import datetime, timezone

from collect import load
from digest import DAYS, TZ
from notify import SENT, send

CHANNEL_TEXT = "☕ Bugünün özeti biraz gecikti. Hazır olunca burada paylaşacağız."


def late(now, sent):
    """The runs that ask this are over 30 minutes apart, so only one falls in this half hour."""
    local = now.astimezone(TZ)
    return 10 <= (local.hour - 7) * 60 + local.minute < 40 and sent != f"{local:%Y-%m-%d}"


def owner_text(digest):
    problem = "Özet hazır ama Telegram mesajı gönderilemedi." if digest else "Sabah özeti henüz hazırlanamadı."
    return f"🔧 Kincik'te sorun var: {problem} Yarım saatte bir yeniden deniyorum."


def main():
    now = datetime.now(timezone.utc)
    today = f"{now.astimezone(TZ):%Y-%m-%d}"
    if not late(now, load(SENT, today)):
        print("Nothing to say")
        return
    try:
        send(os.environ["TELEGRAM_CHAT_ID"], owner_text(load(DAYS / f"{today}.json", None)))
    finally:
        send(os.environ["TELEGRAM_CHANNEL"], CHANNEL_TEXT)


if __name__ == "__main__":
    main()
