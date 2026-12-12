"""Send maintenance notices to the gateway's own Telegram home channel."""
import json
from pathlib import Path
import sys
import urllib.parse
import urllib.request

settings = {}
for line in (Path.home() / ".hermes/.env").read_text().splitlines():
    key, _, value = line.partition("=")
    if key in ("TELEGRAM_HOME_CHANNEL", "TELEGRAM_BOT_TOKEN"):
        settings[key] = value.strip().strip("\"'")
try:
    message = sys.argv[1]
    if message.endswith(".service"):
        message = f"{message} failed. Check journalctl --user -u {message} before retrying."
    data = urllib.parse.urlencode(dict(chat_id=settings["TELEGRAM_HOME_CHANNEL"], text=message))
    url = "https://api.telegram.org/bot" + settings["TELEGRAM_BOT_TOKEN"] + "/sendMessage"
    with urllib.request.urlopen(url, data.encode(), timeout=20) as response:
        if not json.load(response)["ok"]:
            raise ValueError
except Exception:
    sys.exit("Telegram did not confirm delivery.")
