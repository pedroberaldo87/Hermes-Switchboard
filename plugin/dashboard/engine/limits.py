"""How much of each account's plan is used, asked through Hermes. Read only; a reading is kept for two minutes."""
from __future__ import annotations

import os
import re
import threading
import time

from . import pool, store

KEEP_S, AGAIN_S = 120, 10
_NO_LOGIN = re.compile(r"\blog ?in\b|\b(signed|logged) out\b", re.I)  # how Hermes' readers say it
_kept: dict[tuple[str, str], tuple[float, dict]] = {}
_reading: dict[tuple[str, str], threading.Lock] = {}
_who: dict[tuple[str, str], str] = {}  # stays on the server: the screen gets only a mark of it


def _shape(shot, slot: tuple[str, str] = ("", "")) -> dict:
    if shot is None:
        return {"windows": [], "plan": "", "reason": "", "signed_out": False}
    if identity := getattr(shot, "identity", None):  # who Hermes says the login belongs to, never the login
        _who[slot] = str(identity)
    reason = "" if shot.windows else (shot.unavailable_reason or "")
    return {"plan": shot.plan or "", "read_at": time.time(), "reason": reason,
            "signed_out": bool(_NO_LOGIN.search(reason)),
            "windows": [{"label": w.label, "used": w.used_percent, "detail": w.detail or "", "scope": w.scope,
                         "resets": w.reset_at.timestamp() if w.reset_at else None} for w in shot.windows]}


def _ask(provider: str, key: str) -> dict:
    from agent.account_usage import fetch_account_usage

    from . import accounts
    if key == "own" and provider in accounts.OWN_STATUS:  # one login per install, kept by that provider's own plugin
        with store.signed(store.root()):
            return _shape(fetch_account_usage(provider))
    pools = pool.owners(provider)
    if key.startswith("dir:") and (at := pool.folders(pools).get(key)):
        if not os.path.isdir(at[0]):  # Claude Code would create it just by being asked
            return {"windows": [], "plan": "", "reason": "signed out", "signed_out": True}
        from . import who
        with store.signed(store.root()):
            got = _shape(fetch_account_usage(provider, api_key=pool.DIR_PREFIX + at[0]))
        return {**got, "locked": got["signed_out"] and who.locked()}
    for _, home, found in pools:
        for row in found:
            if pool.account_key(row) == key:
                with store.signed(home):
                    return _shape(fetch_account_usage(provider, api_key=row.runtime_api_key, base_url=row.runtime_base_url,
                                                      read_only=True, identity_id=row.id), (provider, key))
    raise store.Refused("account_gone")


def read(provider: str, key: str, now: bool = False) -> dict:
    slot = (provider, key)
    with _reading.setdefault(slot, threading.Lock()):
        kept = _kept.get(slot)
        if kept and kept[1].get("locked"):  # worth nothing once the Keychain opens
            from . import who
            kept = kept if who.locked() else None
        if kept and time.monotonic() - kept[0] < (AGAIN_S if now else KEEP_S):
            return kept[1]
        _kept[slot] = (time.monotonic(), _ask(provider, key))
        return _kept[slot][1]


def identity(provider: str, key: str) -> str:
    """A mark of the account behind a login, or empty when its provider does not say."""
    from . import who
    if (provider, key) not in _who:
        read(provider, key)
    return who.mark(_who.get((provider, key), ""))


def dead(provider: str, key: str) -> bool:
    """A login still written down that its provider no longer takes. For the screen, and only when the last reading said
    so: that one is asked again, as the user may have signed in elsewhere. Before touching a login, refused_now()."""
    kept = _kept.get((provider, key))
    if not kept or not kept[1]["signed_out"]:
        return False
    try:
        return read(provider, key, now=True)["signed_out"]
    except Exception:
        return True


def refused_now(provider: str, key: str) -> bool:
    """Does the provider refuse this login at this moment? Asked anew; a failure to ask is raised, never taken for a yes."""
    forget(provider, key)
    return read(provider, key)["signed_out"]


def forget(provider: str, key: str) -> None:
    """After a new sign-in in the same place."""
    _kept.pop((provider, key), None)
    _who.pop((provider, key), None)


def refuse_signed_out(provider: str, key: str) -> None:
    """A Claude Code folder can exist with nobody signed in. Asked before a change; no answer does not stop it."""
    if not key.startswith("dir:"):
        return
    try:
        got = read(provider, key)
        if got["signed_out"]:  # an old "no" may be over
            got = read(provider, key, now=True)
    except Exception:
        return
    if got["signed_out"]:
        raise store.Refused("keychain_locked" if got.get("locked") else "signed_out")
