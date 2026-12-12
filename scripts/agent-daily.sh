#!/bin/bash
set -euo pipefail
cd "$HOME"
state="${XDG_STATE_HOME:-$HOME/.local/state}/agent-maintenance"
mkdir -p "$state"
exec 9>"$state/run.lock"
flock -w 900 9
# Keep old binaries available to running turns.
mise upgrade --yes --global --no-prune codex claude copilot
codex_version="$(codex --version)"
claude_version="$(claude --version)"
copilot_version="$(copilot --version)"
printf '%s\n' "$codex_version" "$claude_version" "${copilot_version%%$'\n'*}" > "$state/versions.next"
cat "$state/versions.next"
if ! cmp -s "$state/versions.next" "$state/versions"; then
    python3 "$HOME/.local/share/chezmoi/scripts/agent-notify.py" "Agent CLI versions
$(cat "$state/versions.next")"
fi
mv "$state/versions.next" "$state/versions"
