"""Report only when both local maintenance schedules are healthy."""

import json
import os
from datetime import datetime, timedelta
from pathlib import Path
import re
import subprocess
import sys


def require(ok, reason):
    if not ok:
        sys.exit(reason)


def status(unit, field):
    return subprocess.check_output(
        ["systemctl", "--user", "show", unit, "--property", field, "--value"],
        text=True, timeout=10).strip()


def schedule(now, directory, name, hour, grace, weekly=False):
    timer = name + ".timer"
    require(status(timer, "ActiveState") == "active" and status(timer, "UnitFileState") == "enabled",
            timer + " disabled or inactive")
    require(status(name + ".service", "Result") == "success", name + " failed")
    require(not (directory / (name + "-failed")).exists(), name + " needs a successful retry")
    due = now.replace(hour=hour, minute=0, second=0, microsecond=0)
    if weekly:
        due -= timedelta(days=(now.weekday() + 1) % 7)
    if now < due + timedelta(hours=grace):
        due -= timedelta(days=7 if weekly else 1)
    if (directory / "enrolled").stat().st_mtime > due.timestamp():
        return
    data = Path(os.getenv("XDG_DATA_HOME", Path.home() / ".local/share"))
    trigger = data / "systemd/timers" / ("stamp-" + timer)
    success = directory / (name + "-success")
    require(trigger.exists() and due.timestamp() <= trigger.stat().st_mtime <= now.timestamp(),
            timer + " missed its run")
    # During the next run, the timer stamp advances before the completion deadline.
    require(success.exists() and due.timestamp() <= success.stat().st_mtime <= now.timestamp(),
            name + " overdue")


def report():
    url = subprocess.check_output(
        ["with-op", "bash", "-c", 'op read "op://$OP_VAULT/Honeybadger - Maintenance check-in/credential"'],
        text=True, timeout=20).strip()
    require(re.fullmatch(r"https://api\.honeybadger\.io/v1/check_in/[A-Za-z0-9_-]+", url),
            "Invalid Honeybadger check-in URL")
    # Pass the URL on stdin so process listings and errors contain no token.
    response = subprocess.check_output(
        ["curl", "-q", "--silent", "--max-time", "15", "--output", "/dev/null",
         "--write-out", "%{http_code}", "--config", "-"],
        input=f'url = "{url}"\n', text=True)
    require(response.startswith("2"), f"Honeybadger returned HTTP {response}")
    print("Daily and weekly checks passed. Honeybadger accepted the check-in.")


if __name__ == "__main__":
    state = Path(os.getenv("XDG_STATE_HOME", Path.home() / ".local/state")) / "agent-maintenance"
    state.mkdir(parents=True, mode=0o700, exist_ok=True)
    current = datetime.now()
    schedule(current, state, "agent-daily", 3, 1)
    schedule(current, state, "agent-maintenance", 4, 4, weekly=True)
    if "--local" not in sys.argv:
        report()
