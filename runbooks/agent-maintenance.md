# Agent maintenance

Use one workstation on the default branch. Run the commands below in its active chezmoi repository. The systemd user timers use the machine's local time. Lingering keeps them running after logout.

1. Check the remote, the sync result and active sessions with `python3 scripts/agent-maintenance.py --check`.
2. When both services are idle, run `python3 scripts/agent-maintenance.py --test-rollback`.
3. Check that both services returned and the workstation checks passed.
4. Run `touch ~/.local/state/agent-maintenance/enrolled` once. Keep the original timestamp on subsequent applies.
5. Run `chezmoi-with-op apply`.
6. Start each service with `systemctl --user start agent-daily.service` and `systemctl --user start agent-maintenance.service`.
7. Check `systemctl --user list-timers 'agent-*'` and `python3 scripts/agent-heartbeat.py --local`.

The [daily script](../scripts/agent-daily.sh) updates Codex, Claude Code and Copilot through mise at 03:00. It retains old binaries for running processes. The [weekly script](../scripts/agent-maintenance.py) checks stable releases on Sunday at 04:00. It checks the installed versions before waiting. If an update is available, it waits with no time limit until Hermes, T3 and Browser Use are idle. It logs the busy services once when the wait starts. The unit has no start timeout, so systemd does not stop the wait. After the wait, it reads the pin again, because sync can change the checkout in the meantime. It asks the running Hermes gateway for its live work, because the count in `gateway_state.json` can stay above zero after work ends. It updates the standalone Browser Use package through uv and checks its package version separately from its CLI version.

Each service update stops the idle service and copies its files before changing the pin. The updater checks the signed change, applies it and runs [workstation assertions](../tests/assertions.sh) before pushing. Maintenance skips the paid search test. The remaining live model checks use subscriptions. After the push, it checks the remote and records the applied revision. The [Telegram sender](../scripts/agent-notify.py) reads the gateway's home channel and bot settings. It can report changes and failures while the gateway is down. It retries network errors twice. If Telegram accepts a message but loses the response, a retry can duplicate it. The next weekly run retries an unconfirmed change notice before updating.

## Recovery

Inspect `journalctl --user -u agent-maintenance.service` and the private directory `~/.local/state/agent-maintenance`. If set, `XDG_STATE_HOME` replaces `~/.local/state`. The rollback test restores the installed software at its current version. It does not test database downgrades. Keep a separate backup before a migration.

A failed check before publication restores the old software when the checkout is unchanged and the service is idle. Never replace live session databases with the backup. A pending record blocks further upgrades. After an interrupted push, compare local and remote commits before taking action. Follow the [publication policy](../policies/git.md). Clear the record only after both services and the applied revision match the verified remote.

## External monitoring

1. Create a Login named `Honeybadger` in the agent's vault before [Developer signup](https://app.honeybadger.io/users/sign_up?plan=developer). Use the agent's own mailbox.
2. Confirm the account and the free plan. Create one simple check-in for maintenance with a 30-minute period and 15 minutes of grace.
3. Save its URL as the credential of `Honeybadger - Maintenance check-in` in the same vault. Link the API Credential to the Login per the [credential policy](../policies/credentials.md).
4. Enable missing and recovery notices for the agent and the confirmed owner address. Test both events with a labeled short check-in. Restore the normal period and grace.
5. Run `touch ~/.local/state/agent-maintenance/monitored` and `chezmoi-with-op apply`.
6. Start `systemctl --user start agent-heartbeat.service`. Verify receipt in [Honeybadger](https://app.honeybadger.io/).

The [heartbeat](../scripts/agent-heartbeat.py) checks both timers every 15 minutes. It requires a timer trigger and a successful run by 04:00 daily and 08:00 on Sunday. The first deadline follows enrollment. A weekly update that still waits for idle sessions at 08:00 stops reports until it succeeds. A failed job stops reporting until a successful retry. A host outage, a failed timer or lost vault access also stops reports. Inspect `journalctl --user -u agent-heartbeat.service` for the failed condition.
