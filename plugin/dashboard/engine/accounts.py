"""Everything the screen and the chat command show: subscriptions, their accounts and who uses which."""
from __future__ import annotations

import contextlib
import logging
import os
import time
from concurrent.futures import ThreadPoolExecutor
from contextvars import copy_context

from . import limits, pool, store, who
from .store import Refused

log = logging.getLogger(store.PLUGIN_ID)

# (provider id in Hermes, name on screen, how another account joins: "code" = Hermes' device-code sign-in run from the
# panel, "page" = Claude Code's own sign-in, whose code the user brings back, "accounts" = Hermes' own Accounts screen,
# "" = not from here)
KNOWN = (
    (pool.CLAUDE, "Claude", "page"),
    ("anthropic", "Claude API login", ""),
    ("openai-codex", "OpenAI", "code"),
    ("google-ai-ultra", "Google AI", ""),
    ("xai-oauth", "Grok", "code"),
    ("copilot", "GitHub Copilot", ""),
    ("minimax-oauth", "MiniMax", "code"),
    ("qwen-oauth", "Qwen", ""),
    ("nous", "Nous Portal", ""),
    ("opencode-go", "OpenCode Go", ""),
    ("kimi-coding", "Kimi Code", ""),
)
OWN_STATUS = {"google-ai-ultra"}  # one login, kept by that provider's plugin and not in the pool
KEY_PLANS = {"opencode-go", "kimi-coding"}  # plans signed in with a key; elsewhere a key is metered API use


def _names_file():
    return store.data_dir() / "names.json"


def _listed_file():
    return store.data_dir() / "listed.json"


def listed(line: list | None = None) -> list:
    """The accounts in the order /accounts last showed them, or empty. With *line*, that is the order from now on."""
    if line is None:
        return store.read_json(_listed_file(), [])
    if line != listed():
        with contextlib.suppress(OSError):
            store.write_json(_listed_file(), line)
    return line


def damaged() -> bool:
    """Is a file with something the user chose, or with where the Claude logins are, unreadable?"""
    from . import auto
    return any(map(store.damaged, (_names_file(), auto._file(), pool._known_file())))


def rename(provider: str, key: str, name: str) -> None:
    pools = pool.owners(provider)
    if not any(pool.account_key(r) == key for _, _, found in pools for r in found) and not (
            provider == pool.CLAUDE and key in pool.folders(pools)):
        raise Refused("account_gone")
    names = store.read_json(_names_file(), {})
    slot = f"{provider}|{key}"
    names.pop(slot, None)
    if name := " ".join(name.split())[:60]:  # one line: a name must not draw lines of its own in the chat
        names[slot] = name
    store.write_json(_names_file(), names)


def forget_mail(provider: str, key: str, email: str) -> None:
    """A name that is the e-mail of whoever was signed in there before would now name the wrong person."""
    names = store.read_json(_names_file(), {})
    old = str(names.get(f"{provider}|{key}") or "")
    if "@" in old and old.lower() != email.lower():
        del names[f"{provider}|{key}"]
        store.write_json(_names_file(), names)


def _extra_providers() -> list[tuple[str, str, str]]:
    """Agent-CLI subscriptions that other plugins add (Cursor and the like) and that keep accounts in the pool."""
    from providers import list_providers
    known = {k[0] for k in KNOWN}
    return [(p.name, p.display_name or p.name, "accounts") for p in list_providers()
            if p.auth_type == "external_process" and p.name not in known]


def _asking(provider: str, mains: dict) -> dict[str, str]:
    """profile -> model, of the profiles that answer with this provider by default."""
    return {name: model for name, (names, model) in mains.items() if provider in names}


def _own_status(provider: str, asking: dict) -> list[dict]:
    from providers import get_provider_profile
    ask = getattr(get_provider_profile(provider), "account_status", None)
    s = (ask() if callable(ask) else None) or {}
    if not s.get("logged_in") and not s.get("expired"):
        return []
    email = str(s.get("email") or "")
    return [{"id": "own", "name": email, "email": email, "signed_in": bool(s.get("logged_in")), "in_use": True, "profiles": 1,
             "rests_until": None, "used_by": sorted(asking)}]


def _accounts(provider: str, asking: dict) -> dict:
    pools = pool.owners(provider)
    if provider not in KEY_PLANS:
        pools = [(n, h, [r for r in found if r.auth_type != "api_key"]) for n, h, found in pools]
    # With no row at all, Claude still answers with the login of a folder: one account, used by whoever asks for Claude.
    if not any(found for _, _, found in pools) and not (provider == pool.CLAUDE and asking):
        return {"accounts": [], "total": 0, "auto": False, "live": False}
    uses = pool.uses(provider, pools)
    shared = {pool.account_key(r) for name, _, found in pools if name == "default" for r in found}
    listed: dict[str, dict] = {}
    for _, _, found in pools:
        for r in found:
            # The default's row comes first and is the one a change needs alive. A Claude Code folder may have been signed
            # in again since its row was written: the reading of its limits tells.
            a = listed.setdefault(pool.account_key(r), {
                "name": "", "email": "", "signed_in": r.last_status != "dead" or bool(pool.folder(r)), "rests_until": None})
            label = r.label or ""
            if "@" in label:
                a["email"] = a["email"] or label
            elif label and label not in ("device_code", "Claude Code") and not label.isupper():
                a["name"] = a["name"] or label
            a["rests_until"] = a["rests_until"] or pool.rests_until(r)
    if provider == pool.CLAUDE:
        for key, (path, label) in pool.folders(pools).items():
            mail = label if "@" in label else ""
            listed.setdefault(key, {"name": "" if mail or label == "Claude Code" else label, "email": mail,
                                    "signed_in": os.path.isdir(path), "rests_until": None})
            shared.add(key)
    names = store.read_json(_names_file(), {})
    out = []
    for key, a in sorted(listed.items()):  # a fixed order: the numbers in /accounts must not move after a change
        name = " ".join(str(names.get(f"{provider}|{key}") or a["name"] or a["email"]).split())
        out.append({"id": key, **a, "name": name, "in_use": False,
                    "profiles": sum(1 for u in uses.values() if u == key),
                    "used_by": [n for n, u in uses.items() if u == key and n in asking],
                    # A login only some profile has cannot serve the others, so it is shown and not offered.
                    "only": None if key in shared else next((n for n, u in uses.items() if u == key), "?")})
    top = max(out, key=lambda a: a["profiles"])
    top["in_use"] = top["profiles"] > 0
    free = [sum(1 for r in found if r.last_status != "dead" and not pool.rests_until(r)) for _, _, found in pools]
    return {"accounts": out, "total": sum(1 for u in uses.values() if u), "auto": max(free) > 1,
            # A chat opened on a row stays on it; without rows Claude reads the setting again for every message.
            "live": provider == pool.CLAUDE and not any(found or pool._has_token(home) for _, home, found in pools)}


def block(provider: str) -> dict:
    """The accounts of one subscription, and the model of each profile that answers with it."""
    asking = _asking(provider, {name: pool.main(home) for name, home in store.profiles()})
    return {**_accounts(provider, asking), "models": asking}


def current(block: dict) -> dict | None:
    return next((a for a in block["accounts"] if a["in_use"]), None)


def state() -> list[dict]:
    """One block per subscription that has an account. A block that fails says so and hides no other."""
    from providers import get_provider_profile
    out = []
    # With no account yet, only what can be signed in to from here is worth a card. Claude needs its provider's plugin.
    empty = {"openai-codex", *([pool.CLAUDE] if get_provider_profile(pool.CLAUDE) else [])}
    mains = {name: pool.main(home) for name, home in store.profiles()}
    for provider, name, join in (*KNOWN, *_extra_providers()):
        block = {"id": provider, "name": name, "join": join, "accounts": [], "total": 0, "auto": False, "error": None,
                 "live": False}
        try:
            asking = _asking(provider, mains)
            if provider in OWN_STATUS:
                block["accounts"] = _own_status(provider, asking)
                block["total"] = 1
            else:
                block.update(_accounts(provider, asking))
        except Refused as r:
            block["error"] = {"key": r.key, **r.values}
        except Exception as e:
            log.warning("%s: %s", provider, type(e).__name__)  # never the text: it can quote a credential
            block["error"] = {"key": "unexpected", "cause": type(e).__name__}
        if block["accounts"] or block["error"] or provider in empty:
            out.append(block)
    return out


def look() -> list[dict]:
    """state() for a screen that puts machines side by side: each account also says whose it is. It changes nothing."""
    from . import auto
    blocks = state()
    for b in blocks:
        b["change"] = auto.shown(b["id"]) if len(b["accounts"]) > 1 and b["id"] not in OWN_STATUS else None
    paths = {k: v[0] for k, v in pool.folders(pool.owners(pool.CLAUDE)).items()}

    def ask(provider: str, a: dict) -> None:
        path = paths.get(a["id"], "") if provider == pool.CLAUDE else ""
        a["who"] = who.of(provider, a, path)
        said = who.claude(path) if path else None
        if said:
            a["signed_in"] = said["in"] and not limits.dead(provider, a["id"])
            a["locked"] = said["locked"]
            a["email"] = said["email"] or a["email"]
            a["name"] = a["name"] or a["email"]
    with ThreadPoolExecutor(8) as together:  # each one can take a second, and the user is looking
        for done in [together.submit(copy_context().run, ask, b["id"], a) for b in blocks for a in b["accounts"]]:
            done.result()
    return blocks


# --- profiles left without quota ----------------------------------------------

def at_limit(windows: list, model: str, limit: float = 100) -> list[dict]:
    """The windows at the limit that stop this model. "Fable week" stops only a Fable model; the others stop them all."""
    now = time.time()
    return [w for w in windows if w["used"] is not None and w["used"] >= limit and (not w["resets"] or w["resets"] > now)
            and (w["scope"] != "model" or w["label"].split()[0].lower() in model.lower())]


def stuck() -> list[dict]:
    """The profiles whose default account has nothing left: who, which account, when it is back and where to go."""
    out = []
    mains = {name: pool.main(home) for name, home in store.profiles()}
    for block in state():
        models = _asking(block["id"], mains)
        seen: dict[str, dict | None] = {}

        def read(a: dict, provider: str = block["id"], seen: dict = seen) -> dict | None:
            if a["id"] not in seen:
                try:
                    seen[a["id"]] = limits.read(provider, a["id"])
                except Exception:  # no reading, no alarm
                    seen[a["id"]] = None
            return seen[a["id"]]

        for a in block["accounts"]:
            got = read(a) if a["used_by"] and a["signed_in"] else None
            ends = {n: over for n in a["used_by"] if (over := at_limit(got["windows"], models.get(n, "")))} if got else {}
            if not ends:
                continue
            room = []
            for other in block["accounts"]:
                if other is a or not other["signed_in"] or other.get("only"):
                    continue
                if (other["rests_until"] or pool.NO_END + time.time()) < time.time() + pool.NO_END / 2:
                    continue  # the user gave it a rest until some hour; the rest a change gives has no end in sight
                r = read(other)
                if r and not r["signed_out"] and r["windows"] and not any(at_limit(r["windows"], models[n]) for n in ends):
                    room.append((max(w["used"] or 0 for w in r["windows"]), other["id"]))
            back = [w["resets"] for over in ends.values() for w in over]
            out.append({"provider": block["id"], "account": a["id"], "profiles": list(ends),
                        "back": max(back) if all(back) else None, "go": min(room)[1] if room else None})
    return out
