"""Whose account it is, so that the same one is a single card on every machine. Ids and folders are not the same there."""
from __future__ import annotations

import contextlib
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import uuid

from . import limits, pool, store

KEEP_S, AGAIN_S = 600, 10
_said: dict[str, tuple[float, dict | None]] = {}
_writing = threading.Lock()


def mark(identity: str) -> str:
    """The same for the same person on any machine, in place of the e-mail. Whoever already has the e-mail can check it."""
    return uuid.uuid5(uuid.NAMESPACE_URL, identity.strip().lower()).hex[:16] if identity.strip() else ""


def cli() -> str | None:
    """The Claude Code that Hermes runs: the one the user named, or the one its provider found."""
    from providers import get_provider_profile
    runs = get_provider_profile(pool.CLAUDE)
    named = [os.environ.get(v, "").strip() for v in getattr(runs, "process_command_env_vars", None) or ()]
    # A Hermes opened by the system does not have the user's own folder in its PATH.
    places = os.pathsep.join([os.environ.get("PATH", os.defpath), os.path.expanduser("~/.local/bin")])
    names = (*named, getattr(runs, "process_command", ""), "claude")
    return next((found for n in names if n and (found := shutil.which(os.path.expanduser(n), path=places))), None)


def env(folder: str, *, network: bool = False) -> dict[str, str]:
    """For Claude Code to work on the login of this folder and no other. Its own default folder goes without the variable."""
    out = store.small_env(network=network, claude=True)
    if os.name == "posix":
        # Claude Code needs the local login identity to find its Keychain entry.
        import pwd
        out["USER"] = out["LOGNAME"] = pwd.getpwuid(os.getuid()).pw_name
    if folder != os.path.realpath(os.path.expanduser("~/.claude")):
        out["CLAUDE_CONFIG_DIR"] = folder
    return out


def locked() -> bool:
    """On a Mac Claude Code keeps logins in the Keychain, which stays locked for a Hermes opened from another machine:
    "nobody is signed in" is then not to be believed, and a new login could not be saved. Only the lock is asked about."""
    if sys.platform != "darwin":
        return False
    try:
        return subprocess.run(["/usr/bin/security", "show-keychain-info", os.path.expanduser("~/Library/Keychains/login.keychain-db")],
                              env={}, stdin=subprocess.DEVNULL, capture_output=True,
                              timeout=10).returncode == 36  # no window to unlock it
    except (OSError, subprocess.SubprocessError):
        return False


def _file():
    return store.data_dir() / "who.json"


def owner(folder: str) -> str:
    """The mark of whoever was last signed in to this folder, still known after a sign-out."""
    return str(store.read_json(_file(), {}).get(pool.folder_key(folder)) or "")


def remember(folder: str, whose: str) -> None:
    with _writing:
        known = store.read_json(_file(), {})
        if whose and known.get(pool.folder_key(folder)) != whose:
            store.write_json(_file(), {**known, pool.folder_key(folder): whose})


def sign_out(folder: str) -> bool:
    """Claude Code's own sign-out, for a login that came in by mistake. True when nobody is signed in there any more."""
    program = cli()
    if program and os.path.isdir(folder):
        with contextlib.suppress(OSError, subprocess.SubprocessError):
            subprocess.run([program, "auth", "logout"], env=env(folder), cwd=store.data_dir(), stdin=subprocess.DEVNULL,
                           capture_output=True, timeout=30)
    said = claude(folder, now=True)
    return bool(said) and not said["in"]


def claude(folder: str, now: bool = False) -> dict | None:
    """{"in": is a subscription signed in, "email": whose, "locked": not in, but asked with the Keychain locked} by Claude
    Code's own offline command; None when it does not say."""
    kept = _said.get(folder)
    if kept and kept[1] and kept[1]["locked"] and not locked():
        kept = None
    if kept and not now and time.monotonic() - kept[0] < (KEEP_S if kept[1] and kept[1]["in"] else AGAIN_S):
        return kept[1]
    out = None
    program = cli()
    if program and os.path.isdir(folder):  # it would create the folder just by being asked
        try:
            r = subprocess.run([program, "auth", "status"], env=env(folder), cwd=store.data_dir(), stdin=subprocess.DEVNULL,
                               capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20)
            said = json.loads(r.stdout)
            plan = said.get("loggedIn") is True and said.get("authMethod") == "claude.ai"
            if isinstance(said.get("loggedIn"), bool):
                out = {"in": plan, "email": str(said.get("email") or "") if plan else "", "locked": not plan and locked()}
        except (OSError, ValueError, AttributeError, subprocess.SubprocessError):
            pass
    _said[folder] = (time.monotonic(), out)
    return out


def of(provider: str, account: dict, folder: str = "") -> str:
    """The mark of an account of accounts.state(), or empty when nobody can tell."""
    if folder:
        said = claude(folder)
        if said and said["email"]:
            remember(folder, mark(said["email"]))
            return mark(said["email"])
        # Signed out: whoever was here last still tells which account is missing.
        return owner(folder) or mark(next((x for x in (account["email"], account["name"]) if "@" in x), ""))
    if not account["signed_in"]:
        return mark(account["email"])
    try:
        return limits.identity(provider, account["id"]) or mark(account["email"])
    except Exception:  # no answer from the provider hides no account
        return mark(account["email"])
