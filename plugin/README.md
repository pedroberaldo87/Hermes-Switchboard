# Hermes Switchboard

See how much of each subscription is left, and change account in every Hermes profile with one click.

- **Status bar:** a card for each subscription in use, filled up to the limit closest to its end. From 75% on, the spare
  account shows beside it.
- **Hover:** every limit of the account in use, and when it renews.
- **Click:** choose a machine, or all of them, and the account to use there. One click changes it, one click undoes it.
- **Chat:** `/accounts` shows the limits, and `/accounts use 2` changes account.

Hermes keeps your logins. The plugin does not open its login file, and has no telemetry.

It changes the order of the accounts in Hermes and which ones rest. It asks `claude auth status` whose login each folder
holds, and runs `claude auth login` or `hermes auth add` only when you ask to sign in. Its own files, in `plugin-data/hermes-switchboard/`, hold account names and a journal of ids.

Installation, tested platforms and limits: see the README at the root of the repository.
