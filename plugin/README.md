# Hermes Switchboard

See how much of each subscription is left, and change account in every Hermes profile with one click.

- **Status bar:** the same percentage as the active account’s card, not an average. The spare appears beside it when any limit reaches 75% usage.
- **Settings → Primary limit:** show the session by default or choose Week. If only one limit is available, Switchboard shows it. Alerts and automatic changes still consider both limits.
- **Hover:** every limit of the account in use, and when it renews.
- **Click:** choose a machine, or all of them, and the account to use there. One click changes it, one click undoes it.
- **Chat:** `/accounts` shows the limits, and `/accounts use 2` changes account.
- **When a Claude limit ends in the middle of a chat:** with the automatic change on, the message goes again from the next account. Install the plugin in each profile that should do this. Idea by [@shigaeff](https://github.com/shigaeff).

Hermes keeps your logins. The plugin does not open its login file, and has no telemetry.

Each model request passes through the plugin, so it can act when Claude refuses one. It does not read, change or keep the message.

It changes the order of the accounts in Hermes and which ones rest. It asks `claude auth status` whose login each folder
holds, and runs `claude auth login` or `hermes auth add` only when you ask to sign in. Its own files, in `plugin-data/hermes-switchboard/`, hold account names and a journal of ids.

Sign-in gets selected system and network settings, not the initiating profile’s full environment. `hermes auth add` uses the default Hermes folder.

## Before uninstalling

1. On each machine, send `/accounts release` in a Hermes chat so Hermes can use reserved accounts again.
2. Check each subscription. If one fails to load or an account stays reserved, resolve the issue and retry.
3. Only then run `hermes plugins remove hermes-switchboard`.

Already removed it? Reinstall and enable it, run `/accounts release`, then remove it again.

Installation, tested platforms and limits: see the README at the root of the repository.
