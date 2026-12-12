"""Send maintenance notices to the gateway's own Telegram home channel."""
import json
from pathlib import Path
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

settings = {}
for line in (Path.home() / ".hermes/.env").read_text().splitlines():
    key, _, value = line.partition("=")
    if key in ("TELEGRAM_HOME_CHANNEL", "TELEGRAM_BOT_TOKEN"):
        settings[key] = value.strip().strip("\"'")
message = sys.argv[1]
if message.endswith(".service"):
    message = f"{message} failed. Check journalctl --user -u {message} before retrying."
data = urllib.parse.urlencode(dict(chat_id=settings["TELEGRAM_HOME_CHANNEL"], text=message))
url = "https://api.telegram.org/bot" + settings["TELEGRAM_BOT_TOKEN"] + "/sendMessage"
for delay in (0, 5, 20):
    time.sleep(delay)
    try:
        with urllib.request.urlopen(url, data.encode(), timeout=25) as response:
            if json.load(response)["ok"]:
                print("Telegram accepted the maintenance notice.")
                break
    except urllib.error.HTTPError as error:
        print(f"Telegram returned HTTP {error.code}.", file=sys.stderr)
        if error.code < 500 and error.code != 429:
            sys.exit(1)
    except Exception as error:
        # The exception text can include the bot token.
        print("Telegram request failed:", type(error).__name__, file=sys.stderr)
else:
    sys.exit("Telegram did not confirm delivery.")
