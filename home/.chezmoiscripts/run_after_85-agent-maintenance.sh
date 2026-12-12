#!/bin/bash
set -euo pipefail
state="${XDG_STATE_HOME:-$HOME/.local/state}/agent-maintenance"
systemctl --user daemon-reload
if [[ -f "$state/enrolled" ]]; then
    systemctl --user enable --now agent-daily.timer agent-maintenance.timer
fi
if [[ -f "$state/monitored" ]]; then
    test -f "$state/enrolled"
    systemctl --user enable --now agent-heartbeat.timer
fi
