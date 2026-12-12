# Dotfiles

The agent's Omarchy workstation setup, managed with chezmoi: one command from a fresh Omarchy install to the complete, working account. It is delivered in increments; today it covers the fundamentals: Bash integration, scoped 1Password access, Git/SSH, mail, the Codex and Claude Code CLIs, the Hermes agent harness with its settings and Telegram gateway, T3 Code with its background service, the workspace checkout, and repeatable configuration. See [VISION.md](VISION.md) for the full scope.

**Status:** fresh install, repeat install, reapply, recovery, login, and restart checks pass on a disposable Omarchy 4.0.4 (x86_64) VM.

Read [VISION.md](VISION.md) for scope and [ARCHITECTURE.md](ARCHITECTURE.md) for the bootstrap flow, managed state, and recovery contract.

## Prerequisites

- An installed Omarchy workstation and the intended user account, provided by the platform owner. Run the installer as that user, not root.
- Omarchy's default Bash, Git, OpenSSH, and mise. The installer checks for them and stops with an error if one is missing.
- A 1Password service-account token scoped to the intended vault, with read and write item permissions there. The agent has no 1Password user account; see the [access model](policies/credentials.md#access-model).
- An SSH Key item in that vault, with a valid OpenSSH private key and matching public key suitable for unattended use. The installer selects it by title or item ID (`CHEZMOI_OP_SSH_ITEM`); an ID keeps working if the item is renamed. It is always installed as `~/.ssh/id_ed25519`, whatever the item is called.
- That public key registered to the intended GitHub account for authentication and signing, with read access to the dotfiles repository.
- The agent's workspace repository on GitHub, readable by that account. The installer takes it as `owner/name` (`CHEZMOI_AGENT_WORKSPACE_REPO`) and clones it into `~/brain`.
- A `Purelymail` Login item in that vault with the agent's mailbox address (`username`) and password. Mail is configured from it.
- A Server item in that vault with the account's OS login: `username` (the installing account) and `password`. The installer selects it by title or item ID (`CHEZMOI_OP_ACCOUNT_ITEM`). Setup pipes the password to sudo once to grant the account passwordless sudo, because the agent administers its own VM unattended.
- A `Claude Code - OAuth token` API Credential item in that vault, holding a token the subscription owner created with `claude setup-token`. Apply writes it into Claude Code's settings.
- A `Telegram Bot - API key` API Credential item in that vault, with the bot token (`credential`) and the owner's Telegram user ID (`owner user ID`). An optional `other user IDs` field lists more Telegram user IDs that can talk to the bot, comma-separated. Apply writes these into Hermes' settings. Set `CHEZMOI_OP_TELEGRAM_ITEM` to select another item by title or ID, such as a separate test bot. The installer saves this choice for reapply and future installer runs.
- A `Brave Search - API key` API Credential item in that vault, with a Brave Search API key (`credential`). Hermes uses it for web search.

See [the 1Password setup procedure](skills/1password-setup/SKILL.md) for account preparation.

Claude Code works from the token item. Codex needs two device logins that 1Password cannot hold, one for the CLI and one for Hermes: an attended install signs in whichever is missing and the owner approves each code with the ChatGPT subscription; an unattended install names the missing ones (see [Runtime sign-ins](policies/credentials.md#runtime-sign-ins)).

## Install

```bash
curl -fsSL https://pandivolt.bot/install.sh | bash
```

The installer prompts for missing inputs, then shows a review step. On a rerun, it reuses identity, vault, and item selectors from chezmoi configuration, the token from `~/.config/op/env`, and the workspace repository from `~/brain`'s GitHub SSH origin. Environment overrides take precedence. If a device login expires, rerun the same install command and approve the new code; earlier setup stays applied.

For an unattended fresh install, set every input in the environment and pass `--non-interactive`. An unattended rerun can reuse saved inputs; it fails if any are missing. Keep the token inside a subshell, off the command line and out of shell history:

```bash
(
  read -rsp 'Service account token: ' OP_SERVICE_ACCOUNT_TOKEN && echo
  export OP_SERVICE_ACCOUNT_TOKEN
  export CHEZMOI_AGENT_NAME="..." CHEZMOI_AGENT_EMAIL="..." \
    CHEZMOI_AGENT_HANDLE_GITHUB="..." CHEZMOI_AGENT_WORKSPACE_REPO="owner/name" \
    CHEZMOI_OP_VAULT="..." CHEZMOI_OP_SSH_ITEM="..." CHEZMOI_OP_ACCOUNT_ITEM="..."
  curl -fsSL https://pandivolt.bot/install.sh | bash -s -- --non-interactive
)
```

`https://pandivolt.bot/install.sh` redirects to `install.sh` on this repository's `main` branch.

The source comes from `https://github.com/<GitHub handle>/dotfiles.git`. Its tracking branch defaults to `main`. Set `CHEZMOI_DOTFILES_BRANCH` for a machine that must track another branch. The installer saves it as `data.dotfiles_branch` in chezmoi configuration and recovers it on reruns. Old configurations without this key use `main`.

A normal installer run clones the selected branch or selects it in a clean existing source and fast-forwards from `origin`. Before switching, the current branch and any existing selected branch must track their matching branch on `origin` without unpublished commits. Dirty or detached sources block selection. Choosing a candidate branch does not authorize production rollout. Keep production on `main` and follow [candidate acceptance](runbooks/candidate-validation.md).

After the apply has restored the SSH key, the installer clones the workspace repository into `~/brain` over SSH. When `~/brain` is already a checkout, it leaves it as is.

An install run from a terminal ends with Omarchy's own update, `omarchy-update`, the one Omarchy's first-run notification offers. It asks before it starts and may offer a reboot when it finishes; the setup is already applied by then. A `--non-interactive` run, or one without a terminal, leaves the update for you to run.

### Install an exact revision

To test a pushed commit, fetch the installer and apply the source from the same full SHA:

```bash
sha=<full-40-character-commit-sha>
curl -fsSL "https://raw.githubusercontent.com/PandiVolt/dotfiles/$sha/install.sh" \
  | bash -s -- --revision "$sha"
```

`--revision` or `DOTFILES_REVISION` accepts only a full commit SHA and overrides branch selection for this install. On a fresh install the installer clones the repository and detaches at that commit. On a repeat install it fetches the commit over the existing SSH remote when needed and detaches there. It stops if the commit cannot be fetched or the existing source has local modifications. The saved branch choice remains available for later tracking. A later run without `--revision` refuses a detached source until the operator explicitly checks out the intended tracking branch.

## Result

Open a normal Omarchy terminal:

```bash
op whoami                    # service account; the token stays in op's subshell
with-op bash -c 'op read "op://$OP_VAULT/<item>/<field>"'
chezmoi-with-op apply        # reapply managed files and SSH restoration
ssh -T git@github.com        # authenticates with the restored key
sync-brain-and-dotfiles      # inspect and fast-forward clean tracking checkouts
git commit -S ...            # commits are signed by default
sudo -n true                 # the account has passwordless sudo
himalaya envelope list       # the agent's inbox (password read from 1Password per connection)
codex login --device-auth    # when not signed in (an attended install runs it); the owner approves the code
codex exec "..."             # GPT-6.1 Terra on high, on the ChatGPT login only
claude -p "..."              # Opus 5.5 on the subscription token
hermes auth add openai-codex --type oauth  # when not signed in (an attended install runs it): Hermes' own Codex login
hermes -z "..."               # GPT-6.3 Astra at medium effort through Hermes' own sign-in
t3 service status            # T3 Code's background service, at the version pinned in apply script 70
```

Omarchy remains responsible for its desktop, shell defaults, and existing tools. This repo adds only the account configuration listed in [Managed state](ARCHITECTURE.md#managed-state). See [the recovery contract](ARCHITECTURE.md#recovery) for the limited repair scope.

## Layout

| Path | Role |
| --- | --- |
| `home/` | Chezmoi-managed user files and apply scripts |
| `install.sh` | Bootstrap entry point |
| `policies/` | Configuration, credential, dependency, and Git rules |
| `runbooks/` | Operational procedures |
| `skills/` | Bootstrap procedures |
| `tests/` | Acceptance checks run on the installed Omarchy account |

## Validation

- `tests/assertions.sh` — run as the installed user on the Omarchy target with `CHEZMOI_AGENT_EMAIL`, `CHEZMOI_AGENT_HANDLE_GITHUB`, and `CHEZMOI_AGENT_WORKSPACE_REPO` set. It uses live 1Password and GitHub access and creates one local signed commit in a temporary repository, which it never pushes. It makes one short model call each through Codex and Claude Code, so Codex must be signed in.
- `tests/recovery.sh` — **destructive; disposable or test accounts only.** It deletes and restores the SSH key, the passwordless sudo rule, and the credential env file, and simulates a rotated key with a generated fixture key. It reads the token from stdin for the env-file restore. The live 1Password item and GitHub registration are not changed.

Acceptance testing installs a pushed candidate from the public GitHub repository on a disposable Omarchy VM. Supply `OP_SERVICE_ACCOUNT_TOKEN` through ignored local configuration and use [tests/.env.local.example](tests/.env.local.example) for the remaining input names. Actual tokens, vault/account values, VM addresses, logins, and private platform records are local operational inputs.

## Repository synchronization

Run `hermes cron run sync-brain-and-dotfiles` to trigger synchronization through Hermes and retain its run history. Use `sync-brain-and-dotfiles` directly during recovery to fast-forward the workspace and dotfiles independently and apply changed setup. Apply also registers a Hermes job every five minutes that wakes repair only when needed. The detector fetches dirty checkouts, inventories unpublished work, and bounds publication repair by repository. Setup apply requires the saved dotfiles branch and its matching `origin` upstream. See [skip, retry, and configuration reload behavior](runbooks/sync-brain-and-dotfiles.md).

## T3 Code linking

Follow [the T3 Code linking runbook](runbooks/link-t3-code.md) to link the workstation to the owner's T3 Code.

## Agent updates

On an enrolled workstation, systemd checks Codex, Claude Code and Copilot daily at 03:00 local time. It checks stable T3 Code, Hermes and standalone Browser Use on Sunday at 04:00. See [maintenance and monitoring](runbooks/agent-maintenance.md) for enrollment, recovery and the optional Honeybadger check-in.

Hermes stays at the release that apply script 50 pins. Do not run `hermes update`. A monthly Hermes job sends a Telegram notice when a newer stable release exists. Follow [the Hermes update runbook](runbooks/update-hermes.md) from a terminal session on the workstation.

Commit and push completed brain and setup work with standard Git commands, following the workspace publication policy. Review the signed commit and verify it on the remote. See [candidate acceptance](runbooks/candidate-validation.md) before setup rollout.

## License

MIT
