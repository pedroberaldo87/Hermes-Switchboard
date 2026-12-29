# Hermes Switchboard

<div align="center">

# Every limit. One switch.

You want to know how much of each AI plan is left.<br>You do not want to open three websites to find out.

**Hermes Switchboard shows your account limits in Hermes, and switches account in every profile at once.**

**English** · [Português](README.pt-BR.md)

[![GitHub stars](https://img.shields.io/github/stars/pedroberaldo87/hermes-switchboard?style=for-the-badge&logo=github)](https://github.com/pedroberaldo87/hermes-switchboard/stargazers)
[![License: MIT](https://img.shields.io/badge/license-MIT-yellow.svg?style=for-the-badge)](LICENSE)
![Hermes Agent ≥ 1.0.8](https://img.shields.io/badge/Hermes%20Agent-%E2%89%A5%201.0.8-blueviolet?style=for-the-badge)

[Features](#features) · [Installation](#installation) · [Usage](#usage) · [Privacy](#privacy-and-disclosure) · [How it works](#how-it-works)

**If Hermes Switchboard is useful to you, a star on this repository helps other people find it.**

</div>

![Hermes Switchboard cover: a Greek statue of Hermes as a telephone operator, plugging a glowing blue cable into a switchboard, beside two gauges, one low and one full](assets/hermes-switchboard.jpg)

### What Hermes Switchboard does

<table>
<tr>
<td valign="top">
<ul>
<li><b>Limits on the status bar, always in sight</b></li>
<li><b>Every window of every account in one pop-up</b></li>
<li><b>Tells you if the limit lasts until it renews</b></li>
</ul>
</td>
<td valign="top">
<ul>
<li><b>One click changes account, on one machine or on all</b></li>
<li><b>If one profile fails, that machine goes back</b></li>
<li><b>Works in chat too, with <code>/accounts</code></b></li>
</ul>
</td>
</tr>
</table>

**Hermes keeps your logins. The plugin chooses which one each profile uses.**

![The pop-up with sample data: Claude at 86 percent with two spare accounts below it, OpenAI at 34 percent with one, and the status bar underneath showing both](docs/screenshots/hero.png)

<p align="center"><sub>Every account side by side, with sample data. The status bar stays below.</sub></p>

## About

| It does | It does not |
|:---|:---|
| Show the limits Hermes can read for each account | Invent a number when a provider gives none |
| Change account in every profile, or in none | Change account by itself, unless you turn that on |
| Open the provider's own sign-in for one more account | Ask for a password or keep a token |
| Change the account Hermes uses | Change the Claude, ChatGPT or terminal apps |

> [!WARNING]
> Each provider has its own rules about using more than one account. Read them before you add another.

> [!NOTE]
> Reading limits was **tested** with real accounts on macOS. Changing account was tested with fake accounts only. [What ran, and what has not](#features)

## Features

<table>
<tr>
<td width="50%" valign="top">
<p align="center">
<img src="docs/screenshots/change.png" alt="The pop-up after a change, with sample data: the Work account is now in use, and the footer offers Undo" width="100%">
</p>
<h3>Change account in one click</h3>
<p>Every Hermes profile moves together.</p>
<ul><li>One click takes it back</li><li>If one profile fails, all go back</li></ul>
<p><kbd>Desktop</kbd> <kbd>Chat</kbd></p>
</td>
<td width="50%" valign="top">
<p align="center">
<img src="docs/screenshots/automatic.png" alt="The automatic change settings with sample data: on, at 90 percent, the account that renews first, and which accounts it can use" width="100%">
</p>
<h3>Or let it change by itself</h3>
<p>Off until you turn it on.</p>
<ul><li>You set the percentage and the order</li><li>One setting for each subscription</li></ul>
<p><kbd>Desktop</kbd></p>
</td>
</tr>
</table>

<table>
<tr>
<td width="50%" valign="top">
<p align="center">
<img src="docs/screenshots/machines.png" alt="The pop-up with three machines and All chosen, with sample data: each spare account has a Use on all button" width="100%">
</p>
<h3>All your machines at once</h3>
<p>For a Hermes on more than one computer.</p>
<ul><li>Choose one machine, or all of them</li><li>Logins never travel between them</li></ul>
<p><kbd>Desktop</kbd></p>
</td>
<td width="50%" valign="top">
<p align="center">
<img src="docs/screenshots/hover.png" alt="The summary on hover with sample data: Claude ends Monday at this pace, and OpenAI lasts until it renews" width="100%">
</p>
<h3>Know before it runs out</h3>
<p>Rest the pointer on the status bar.</p>
<ul><li>When the limit ends at this pace</li><li>Notices at 75% and at 90%</li></ul>
<p><kbd>Desktop</kbd></p>
</td>
</tr>
</table>

<details>
<summary><b>Every feature</b></summary>

| Feature | What you get |
|:---|:---|
| **Status bar** | The same percentage as the active account’s card, not an average. The spare appears beside it when any limit reaches 75% usage |
| **Hover** | Every limit of the account in use, and when it renews |
| **Panel** | Choose a machine on top and an account below. Every card shows its limits and which machines use it |
| **All machines** | Change account everywhere at once. It says where a sign-in is still missing |
| **Automatic change** | For each subscription: at which percentage, to which account, and whether it goes back |
| **The chat goes on** | With the automatic change on, a message Claude refuses for a spent limit goes again from the next account, with the same model and history |
| **Forecast** | Whether the limit lasts until it renews, or when it ends |
| **Warnings** | A notice at 75% and at 90%, with a button to change account |
| **Rest** | Keep an account out of use until its limit renews |
| **Use by profile** | Off until you turn it on. Tokens each Hermes profile spent in the last 7 days |
| **Hidden e-mails** | For screenshots and screen sharing. In chat they are always hidden |

</details>

<details>
<summary><b>Subscriptions, and what each one shows</b></summary>

| Subscription | Limits | Change account | Add account |
|:---|:---|:---|:---|
| Claude (Agent SDK login) | Yes | Yes | From the pop-up, on any machine |
| OpenAI (Codex login) | Yes | Yes | From the pop-up |
| Google AI | Yes | No, one login | In its own plugin |
| Grok | Account only | Not tested | From the pop-up |
| Nous Portal, OpenCode Go | Account only | Not tested | In Hermes |
| MiniMax, Qwen, Kimi, GitHub Copilot | Not tested | Not tested | In Hermes |

- **Claude** needs the official `claude-subscription-directsdk` plugin.
- **Google AI** needs the official `google` plugin.

</details>

<details>
<summary><b>What ran, and what has not</b></summary>

- **Automated tests:** the server and the interface, on macOS, with fake accounts.
  - Changing, undoing after a failure and recovering after a crash.
  - Two changes at the same time.
  - A limit that ends in the middle of a chat, with Hermes's own agent and simulated answers from Claude.
- **Real accounts:** reading accounts and limits ran on three Macs.
- **Not run yet:**
  - A change between two real accounts, by hand or automatic.
  - Linux and Windows.

</details>

## Installation

| You need | Notes |
|:---|:---|
| Hermes Agent 1.0.8 or later | With the Desktop app for the status bar |
| One subscription signed in to Hermes | Two or more to change account |

1. Install the plugin:

   ```bash
   hermes plugins install pedroberaldo87/hermes-switchboard/plugin --enable
   ```

2. In Hermes Desktop, open **Hermes Market → Plugins** and turn on **Hermes Switchboard**. The classic layout calls it **Capabilities**.
3. Click the new item on the status bar.

- **Not on the list?** Press `⌘K` (`Ctrl K` on Windows and Linux) and run **Reload desktop plugins**.
- **More than one machine:** install it on each Hermes you want to see.
- **More than one profile:** one install shows and changes the account of all of them.
  - To keep chats going when a Claude limit ends, install it in each profile too: `hermes --profile NAME plugins install pedroberaldo87/hermes-switchboard/plugin --enable`, then restart Hermes.
- **Before uninstalling on each machine**, send `/accounts release` in a Hermes chat to free reserved accounts.
  - Check each subscription. If one fails to load or an account stays reserved, resolve the issue and retry before removing the plugin.
  - Then run `hermes plugins remove hermes-switchboard`.

<details>
<summary><b>Why <code>/accounts release</code> comes first</b></summary>

- It gives the choice of account back to Hermes, on that machine.
- The accounts that were resting and the Claude login folders return to Hermes's list.
- Without it, your logins stay in Hermes, and so does the last choice you made.
- **Already removed?** Install it again, send `/accounts release`, and remove it.

</details>

## Usage

| Where | Try |
|:---|:---|
| Status bar | Rest the pointer on it, or click |
| Pop-up | **Use** on another account. **Undo** takes it back |
| Pop-up | The name of an account, for its details |
| Any chat | `/accounts` to see the limits |
| Any chat | `/accounts use 2` to change account |

<details>
<summary><b>When the change takes effect</b></summary>

- **Claude:** from the next message, in open chats too.
  - A chat opened before the first change may stay on the old account: open a new one.
  - If you had let Hermes itself rotate accounts, open chats stay too.
- **OpenAI:** open chats may stay on the old account. New ones use the new account.
- **A profile with a login of its own** stays on it, and the plugin says which one.
- **Automatic change:** it stays on an account until the percentage you chose.
  - With no other account with room, or no reading of the limits, it changes nothing and says so.
  - Your own click always wins.
  - Hermes must be open on that machine.
- **When a limit ends in the middle of a chat (Claude):** with the automatic change on, it changes account and Hermes sends the message again.
  - It follows your order and the accounts you left out. If none is below your percentage, one with anything left will do.
  - The new account reads the whole conversation once, which uses some of its limit. Any change of account does.
  - With every account full, the chat stops with the limit message, as before.
  - A chat that stays on an old account, as described above, is not moved.
  - It works in the profiles where the plugin is on. See [Installation](#installation).
  - It does not work with `plugins.isolation: host`. The rest of the plugin does.

</details>

## Configuration

- **Your choices** are in the pop-up, behind the settings icon.
- **Automatic change** is beside the name of each subscription with two or more accounts.

<details>
<summary><b>Every setting</b></summary>

| Setting | Default | What it does |
|:---|:---|:---|
| Primary limit | Session | Choose **Week** in Settings to change the card, status bar and hover. If only one limit is available, it always appears. |
| Used or Left | Used | Which side of the percentage you see |
| Automatic change | Off | For each subscription, with two or more accounts |
| Change at | 95% used | From 50% to 100%, one by one or typed |
| Next account | Renews first | Or the order you choose |
| When an earlier one renews | Stay | Or go back to it |
| Accounts it can use | All | Clear the ones to keep out |
| Warn near the limit | On | Notices at 75% and 90% |
| Show use by profile | Off | Reads the session database of each profile |
| Hide e-mails | Off | Shows `a•••` instead of the address |
| Language | Auto | English or Portuguese |

</details>

## Privacy and disclosure

| What | In short |
|:---|:---|
| Logins | Kept by Hermes. The plugin does not open its login file |
| Network | Limits are read through Hermes, from each provider |
| Telemetry | None |

<details>
<summary><b>What it changes in Hermes</b></summary>

- **Account list:** the order of the accounts and which ones rest, through Hermes's own functions.
- **Claude:** the chosen login folder goes in each profile's `config.yaml`, in the Claude provider's `claude_config_dir` setting.
  - The references to login folders leave Hermes's account list. They return with `/accounts release`.
- Changing account does not copy, move or delete a login.

</details>

<details>
<summary><b>What it runs and reads</b></summary>

- **`claude auth status`:** to know whose login each folder holds.
- **What sign-in receives:** only selected system and network settings, not the initiating profile’s full environment.
  - `hermes auth add` uses the default Hermes folder and the running installation’s Python libraries.
  - Claude Code uses the selected login folder. The two macOS utilities receive an empty environment.
- **On a Mac:** `scutil --get ComputerName`, for the name of the machine.
  - And `security show-keychain-info`, which only says whether the Keychain is locked.
- **Only when you sign in:** `claude auth login` for Claude, or `hermes auth add <provider>` for the others.
  - The code you paste goes to Claude Code and is not kept.
  - If you sign in to the wrong account, `claude auth logout` takes that login out again.
- **A Claude token of a profile:** it asks Hermes if there is one, because it would win over your choice.
  - Hermes looks in the profile's `.env` to answer. The plugin does not open that file, and does not keep or show the token.
- **The session database of each profile:** only with **Show use by profile** on.
- **In the background:** the status bar asks for a new reading every one or two minutes.
  - With automatic change on, one Hermes on each machine reads the account in use every two to five minutes.
- **Messages:** each model request passes through the plugin on its way out, so it can act when Claude refuses one.
  - It looks at which provider it goes to and at the error that comes back. It does not read, change or keep what you write.

</details>

<details>
<summary><b>What it keeps, and where</b></summary>

- **`plugin-data/hermes-switchboard/`, in your Hermes folder:**
  - The names you gave to accounts, and the automatic change settings with the last change it made.
  - Where each Claude login folder is, with the e-mail of its account, in plain text. Only your user can open these files.
  - The order `/accounts` last showed, a lock, and a journal while a change is running.
  - A damaged file is kept beside the new one, as `.damaged`.
  - None of them holds a login.
- **`cli-logins/`, in your Hermes folder:** one folder for each new Claude account, written by Claude Code.
- **On your computer:** the Desktop app keeps your display choices and the last warning given.
- **Other machines:** the Desktop app reaches each one through the connection Hermes already has.

</details>

## How it works

| **You** | ⇄ **Pop-up or chat** | ⇄ **Plugin** | ⇄ **Hermes account list** |
|:-:|:-:|:-:|:-:|
| choose an account | shows limits, offers undo | puts it first in each profile | keeps and renews the logins |

- **Before:** the plugin writes down the order each profile had.
- **During:** it moves the account to the front and rests the others.
- **After:** it asks Hermes which account each profile would use. One wrong answer undoes everything.

<details>
<summary><b>Where the code is</b></summary>

| Path | What it holds |
|:---|:---|
| `plugin/dashboard/engine/` | Accounts, limits, change and undo |
| `plugin/dashboard/plugin_api.py` | Routes the interface calls |
| `plugin/command.py` | The `/accounts` command |
| `plugin/desktop/plugin.js` | Status bar, hover and pop-up |
| `testes/` | The tests, written in Portuguese |

</details>

## Security

- Please report vulnerabilities privately, through **Report a vulnerability** in this repository's Security tab.

## Contributing

- Issues and pull requests are welcome, especially from people on Linux and Windows.

## License

[MIT](LICENSE). Made by Pedro Beraldo.

Independent project, not affiliated with or endorsed by Nous Research, Anthropic, OpenAI, Google or any other provider named here.

<details>
<summary><b>Credits and notices</b></summary>

- **Pedro Beraldo** defined the product, its rules and what ships.
- **An AI agent using Claude models** wrote the code and the tests.
- **[@shigaeff](https://github.com/shigaeff)** gave us the idea of going on in the next account when Claude refuses a message.
- **Hermes Agent** is made by Nous Research, under the MIT license.
- Product names belong to their owners.

</details>
