"""Posts the morning message to the Telegram channel, waiting until 07:00 if it is early."""
import json
import os
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

from collect import STATUS, load
from digest import DAYS, TZ

SEND_AT = 7
PICKS = {"kibris": 2, "turkiye": 2, "dunya": 1}
NAMES = {"kibris": "Kıbrıs", "turkiye": "Türkiye", "dunya": "Dünya"}
MONTHS = "Ocak Şubat Mart Nisan Mayıs Haziran Temmuz Ağustos Eylül Ekim Kasım Aralık".split()
WEEKDAYS = "Pazartesi Salı Çarşamba Perşembe Cuma Cumartesi Pazar".split()


def message(digest, now):
    local = now.astimezone(TZ)
    lines = [f"Günaydın! {local.day} {MONTHS[local.month - 1]} {WEEKDAYS[local.weekday()]}"]
    for region, count in PICKS.items():
        cards = [c for c in digest["cards"] if c["region"] == region]  # most important first
        lines += ["", f"{NAMES[region]} ({len(cards)})"] + [f"• {c['title']}" for c in cards[:count]]
    return "\n".join(lines)


def broken_note(status, now):
    day_ago = (now - timedelta(days=1)).isoformat()
    broken = [name for name, s in status.items() if s["error"] and (s["last_ok"] or "") < day_ago]
    return f"24 saattir çalışmayan kaynak: {', '.join(broken)}" if broken else ""


def send(chat, text, link=None):
    body = {"chat_id": chat, "text": text}
    if link:
        body["reply_markup"] = {"inline_keyboard": [[{"text": "Tüm haberleri aç", "url": link}]]}
    url = f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN'].strip()}/sendMessage"
    request = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"})
    try:
        urllib.request.urlopen(request, timeout=30).close()
    except urllib.error.HTTPError as error:
        raise SystemExit(f"Telegram refused the message: {error.code} {error.read().decode()}")


def main():
    now = datetime.now(timezone.utc)
    local = now.astimezone(TZ)
    digest = load(DAYS / f"{local:%Y-%m-%d}.json", None)
    text = message(digest, now)
    note = broken_note(load(STATUS, {}), now)
    wait = (local.replace(hour=SEND_AT, minute=0, second=0, microsecond=0) - local).total_seconds()
    if wait > 0:
        print(f"Waiting {wait / 60:.0f} minutes")
        time.sleep(wait)
    send(os.environ["TELEGRAM_CHANNEL"], text, os.environ["SITE_URL"])
    print("Sent")
    if note:  # only the owner can fix a source, so the channel does not hear about it
        send(os.environ["TELEGRAM_CHAT_ID"], note)


if __name__ == "__main__":
    main()
