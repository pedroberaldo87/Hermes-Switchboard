"""Changing account by itself, for who turns it on: once the one in use reaches the chosen percentage, the next takes over.

It stays on an account until then. Going back to an earlier one when it renews is a choice of its own. One watcher runs on
each machine, whatever the number of Hermes open there, and it asks no provider anything while this is off.
"""
from __future__ import annotations

import contextlib
import logging
import os
import threading
import time

from . import accounts, limits, pool, store, who
from .store import Refused

log = logging.getLogger(store.PLUGIN_ID)

LIMIT, LOWEST = 95, 50
LOOK_S = 30  # how often the settings file is looked at
NEAR_S, FAR_S = 120, 300  # between two readings of the account in use, close to the percentage and far from it
NEAR = 15
TRY_AGAIN_S = 600  # after a change that failed
TELL_AFTER = 3  # failures in a row: one alone may pass, and is not worth a notice


def _file():
    return store.data_dir() / "auto.json"


def _past_file():
    return store.data_dir() / "auto-state.json"


def _ids(value) -> list[str]:
    return list(dict.fromkeys(x for x in value if isinstance(x, str))) if isinstance(value, list) else []


def settings(provider: str) -> dict:
    """*order* empty: the account that renews first goes first. *skip*: never chosen by itself."""
    s = store.read_json(_file(), {}).get(provider)
    s = s if isinstance(s, dict) else {}
    limit = s.get("limit")
    return {"on": s.get("on") is True, "limit": limit if type(limit) is int and LOWEST <= limit <= 100 else LIMIT,
            "back": s.get("back") is True, "order": _ids(s.get("order")), "skip": _ids(s.get("skip"))}


def _past(provider: str) -> dict:
    """*left*: accounts left for being full, oldest first. *held*: chosen by the user when already past the percentage.
    *wait*: when each full account renews, so it is not asked about before. *last*: what was done, for the screen.
    *failed*: since when it cannot work."""
    p = store.read_json(_past_file(), {}).get(provider)
    p = p if isinstance(p, dict) else {}
    wait = p.get("wait")
    return {"left": _ids(p.get("left")), "held": p.get("held") if isinstance(p.get("held"), str) else "",
            "wait": {k: t for k, t in wait.items() if type(t) in (int, float)} if isinstance(wait, dict) else {},
            "last": p.get("last") if isinstance(p.get("last"), dict) else None,
            "failed": p.get("failed") if isinstance(p.get("failed"), dict) else None}


def _keep(path, provider: str, value: dict) -> None:
    store.write_json(path, {**store.read_json(path, {}), provider: value})


def shown(provider: str) -> dict:
    return {**settings(provider), "last": _past(provider)["last"]}


def changes() -> list[dict]:
    """What was done by itself, or that it stopped working, for the notice on the screen. Read from the files alone: this is
    asked every minute."""
    on = {p: _past(p) for p in store.read_json(_file(), {}) if settings(p)["on"]}
    return [{"provider": p, **said} for p, past in on.items() if (said := past["failed"] or past["last"])]


def save(provider: str, on: bool, limit: int, back: bool, order: list, skip: list) -> dict:
    """With the lock held."""
    if type(limit) is not int or not LOWEST <= limit <= 100:
        raise Refused("bad_percent")
    block = accounts.block(provider)
    there = {a["id"] for a in block["accounts"]}
    if not there or provider in accounts.OWN_STATUS:
        raise Refused("account_gone")
    now = accounts.current(block)
    if on and block["auto"] and now and not now["only"]:  # one way of changing at a time: Hermes' own gives way to this one
        pool.switch(provider, now["id"])
    _keep(_file(), provider, {"on": on, "limit": limit, "back": back, "order": [x for x in _ids(order) if x in there],
                              "skip": [x for x in _ids(skip) if x in there]})
    past = _past(provider)
    _keep(_past_file(), provider, {**past, "held": "", "wait": {}, "left": past["left"] if on else []})
    return shown(provider)


def chosen(provider: str, key: str) -> None:
    """The user changed account: it is not undone behind their back, even past the percentage. With the lock held."""
    if provider in store.read_json(_file(), {}):
        _keep(_past_file(), provider, {**_past(provider), "held": key, "left": []})


# --- the decision -------------------------------------------------------------

def _models(block: dict) -> set[str]:
    return set(block["models"].values()) or {""}


def _full(got: dict, models: set[str], limit: float) -> list[dict]:
    """The windows at the percentage that stop somebody here."""
    seen = {w["label"]: w for m in models for w in accounts.at_limit(got["windows"], m, limit)}
    return list(seen.values())


def _read(provider: str, key: str, now: bool = False) -> dict | None:
    """Its limits, or None when nobody can tell: with no reading nothing is changed."""
    try:
        got = limits.read(provider, key, now)
    except Exception:
        return None
    return got if got["windows"] and not got["signed_out"] else None


def _renews(got: dict) -> float:
    """When its longest window ends. What is left there is lost at that hour, so the soonest goes first."""
    ends = [w["resets"] for w in got["windows"] if w["resets"] and w["scope"] != "model" and w["resets"] > time.time()]
    return max(ends, default=float("inf"))


def _with_room(provider: str, block: dict, s: dict, past: dict, among: list | None = None) -> list[str]:
    """The accounts that can take over, best first. Notes in *past* when each full one renews."""
    models, found = _models(block), []
    for a in block["accounts"]:
        key = a["id"]
        if a["in_use"] or not a["signed_in"] or a["only"] or key in s["skip"] or (among is not None and key not in among):
            continue
        if a["rests_until"] and a["rests_until"] < time.time() + pool.NO_END / 2:  # a rest the user gave it
            continue
        if past["wait"].get(key, 0) > time.time():
            continue
        got = _read(provider, key)
        if got is None:
            continue
        if full := _full(got, models, s["limit"]):
            if all(w["resets"] for w in full):
                past["wait"][key] = max(w["resets"] for w in full)
            continue
        used = max(w["used"] or 0 for w in got["windows"])
        found.append((_renews(got), -used, key))
    found.sort()
    ranked = [key for *_, key in found]
    if line := s["order"] or among:  # one that joined later goes to the end of the user's own line
        ranked.sort(key=lambda k: line.index(k) if k in line else len(line))
    return ranked


def _earlier(s: dict, past: dict, now: str) -> list[str]:
    """The accounts left for being full that go before the one in use: in the user's line or, without one, all of them."""
    before = s["order"][:s["order"].index(now)] if now in s["order"] else past["left"]
    return [k for k in past["left"] if k in before and k != now]


def step(provider: str) -> float:
    """Look once and change if it is time. Returns the seconds until the next look."""
    s = settings(provider)
    if not s["on"]:
        return FAR_S
    before = _noted(provider)
    block, past = accounts.block(provider), _past(provider)
    a = accounts.current(block)
    if not a or a["only"] or not a["signed_in"]:
        return FAR_S
    got = _read(provider, a["id"])
    if got is None:
        return NEAR_S
    models = _models(block)
    if past["held"] != a["id"] or not _full(got, models, s["limit"]):
        past["held"] = ""
    limit = 100 if past["held"] else s["limit"]
    full = _full(got, models, limit)
    if full:  # a change is never made on an old reading
        got = _read(provider, a["id"], now=True)
        full = _full(got, models, limit) if got else []
    if full:
        line = _with_room(provider, block, s, past)
    elif s["back"]:
        behind = _earlier(s, past, a["id"])
        line = _with_room(provider, block, s, past, behind) if behind else []
    else:
        line = []
    to = next((k for k in line if _fresh(provider, k, models, s["limit"])), None)
    if to:
        return _change(provider, a, next(x for x in block["accounts"] if x["id"] == to), past, bool(full), (s, before))
    last = past["last"] or {}
    nowhere = bool(last) and last.get("to") is None
    if nowhere and not full:
        past["last"] = None
    elif full and not (nowhere and last.get("from", {}).get("id") == a["id"]):  # said once
        ends = [max(w["resets"] for w in full)] if all(w["resets"] for w in full) else []
        ends += [t for k, t in past["wait"].items() if t > time.time() and k in {x["id"] for x in block["accounts"]}]
        past["last"] = {"at": time.time(), "from": _called(a), "to": None, "renewed": False, "back": min(ends, default=None)}
    if past != before:
        with store.lock():
            if _same(provider, a, (s, before)):
                _keep(_past_file(), provider, past)
    most = max(w["used"] or 0 for w in got["windows"]) if got else limit
    return NEAR_S if most >= limit - NEAR else FAR_S


def _fresh(provider: str, key: str, models: set[str], limit: float) -> bool:
    got = _read(provider, key, now=True)
    return got is not None and not _full(got, models, limit)


def _called(a: dict) -> dict:
    return {"id": a["id"], "name": a["name"]}


def _noted(provider: str):
    return store.read_json(_past_file(), {}).get(provider)


def _same(provider: str, a: dict, seen: tuple) -> bool:
    """With the lock held: since the look began nobody chose an account, not even the same one, or touched the settings."""
    now = accounts.current(accounts.block(provider))
    return bool(now) and now["id"] == a["id"] and (settings(provider), _noted(provider)) == seen


def _change(provider: str, a: dict, to: dict, past: dict, full: bool, seen: tuple) -> float:
    limits.refuse_signed_out(provider, to["id"])
    with store.lock():
        if not _same(provider, a, seen):  # the user was faster
            return LOOK_S
        pool.switch(provider, to["id"])
        left = [k for k in past["left"] if k != to["id"]]
        if full and a["id"] not in left:
            left.append(a["id"])
        _keep(_past_file(), provider, {**past, "left": left, "held": "", "last": {
            "at": time.time(), "from": _called(a), "to": _called(to), "renewed": not full, "back": None}})
    log.info("%s: changed account by itself", provider)
    return NEAR_S


# --- the watcher --------------------------------------------------------------

def _take(provider: str) -> int | None:
    """The right to watch this provider on this machine, held while the file is open. None: another Hermes has it."""
    name = "".join(c if c.isalnum() or c in "-_" else "_" for c in provider)
    fd = os.open(store.data_dir() / f"auto-{name}.lock", os.O_RDWR | os.O_CREAT, 0o600)
    if store.try_lock(fd):
        return fd
    os.close(fd)
    return None


def _failing(provider: str, why: str) -> None:
    """Written down for the screen when it stops working, and taken back when it works again."""
    if bool(_past(provider)["failed"]) == bool(why):
        return
    with contextlib.suppress(Refused, OSError), store.lock():
        _keep(_past_file(), provider, {**_past(provider), "failed": {"at": time.time(), "failed": why} if why else None})


def watch(stop: threading.Event) -> None:
    """Until *stop*. A Hermes that cannot reach the Keychain leaves Claude to one that can."""
    mine: dict[str, int] = {}
    due: dict[str, float] = {}
    failures: dict[str, int] = {}
    seen = None
    try:
        while not stop.wait(LOOK_S):
            try:
                all_of_them = store.read_json(_file(), {})
                if all_of_them != seen:  # just turned on or changed: look now
                    seen, due = all_of_them, {}
            except Exception:
                continue
            for provider in {*all_of_them, *mine}:
                why = ""
                try:
                    if not settings(provider)["on"] or (provider == pool.CLAUDE and who.locked()):
                        if provider in mine:
                            os.close(mine.pop(provider))
                        continue
                    if due.get(provider, 0) > time.monotonic():
                        continue
                    if provider not in mine:
                        fd = _take(provider)
                        if fd is None:
                            continue
                        mine[provider] = fd
                    due[provider] = time.monotonic() + TRY_AGAIN_S
                    due[provider] = time.monotonic() + step(provider)
                except Refused as r:
                    if r.key == "busy":
                        due[provider] = 0
                        continue
                    why = r.key
                except Exception as e:
                    why = type(e).__name__  # never the text: it can quote a credential
                failures[provider] = failures.get(provider, 0) + 1 if why else 0
                if why:
                    log.warning("%s: did not change by itself: %s", provider, why)
                if not why or failures[provider] >= TELL_AFTER:
                    _failing(provider, why)
                if stop.is_set():
                    return
    finally:
        for fd in mine.values():
            os.close(fd)
