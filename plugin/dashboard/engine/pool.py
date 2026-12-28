"""Which account each profile uses, and how to change it, only through the credential pool Hermes publishes.

Switching puts the account first in every profile's pool and rests the others, so Hermes has nowhere to move on its
own when a limit is hit. Nothing here opens auth.json, and no login is copied, refreshed or written by the plugin: a
Claude Code login is a reference to its folder, every other login stays in the row where Hermes keeps it.

Claude is chosen by its provider's own setting, claude_config_dir, which it reads again for every message, so chats
already open follow. A row wins over the setting and holds a chat to the account it was opened with, so the rows that
only point at a folder leave the pool. They are there again while Hermes may change account by itself, which needs them.
"""
from __future__ import annotations

import contextlib
import os
import time
import uuid
from datetime import datetime
from pathlib import Path

from . import store
from .store import Refused

CLAUDE = "claude-subscription-directsdk-experimental"
DIR_PREFIX = "claude-config-dir:"  # how that provider names a login folder in the pool
SETTING = f"plugins.entries.{CLAUDE}.settings.claude_config_dir"
RESTING = "resting"
NO_END = 3650 * 86400  # "until I say so"


def _pool(provider: str, home: Path):
    from agent.credential_pool import load_pool
    with store.scope(home):
        return load_pool(provider)


def rows(provider: str, home: Path) -> list:
    """The profile's rows in the order Hermes uses them. Read only: nothing is seeded, cleared or refreshed."""
    from agent.credential_pool import PooledCredential, read_credential_pool
    with store.scope(home):
        raw = read_credential_pool(provider)
    found = [PooledCredential.from_dict(provider, r) for r in raw if isinstance(r, dict) and r.get("id")]
    return sorted(found, key=lambda e: e.priority)


def folder(row) -> str:
    ref = str(row.access_token or "")
    return os.path.realpath(os.path.expanduser(ref[len(DIR_PREFIX):].strip())) if ref.startswith(DIR_PREFIX) else ""


def folder_key(path: str) -> str:
    return "dir:" + uuid.uuid5(uuid.NAMESPACE_URL, path).hex[:16]


def account_key(row) -> str:
    """The same account has the same key in every profile. It is shown to the screen, so it is never a token."""
    if path := folder(row):
        return folder_key(path)
    # A key from the environment has another row id in each profile; Hermes' fingerprint of it is the same in all.
    print_ = (row.extra or {}).get("secret_fingerprint") if row.auth_type == "api_key" else None
    return "key:" + uuid.uuid5(uuid.NAMESPACE_URL, str(print_)).hex[:16] if print_ else "row:" + row.id


def own_folder(home: Path) -> str:
    """The Claude Code login a profile uses while its pool is empty: its setting, or Claude Code's own default."""
    # Not the provider's login_env(): outside a chat it names a folder to create, and Claude Code then creates it.
    from hermes_cli.config import load_config
    with store.scope(home):
        value = load_config()
    for part in ("plugins", "entries", CLAUDE, "settings", "claude_config_dir"):
        value = value.get(part) if isinstance(value, dict) else None
    chosen = value.strip() if isinstance(value, str) else ""
    return os.path.realpath(os.path.expanduser(chosen or "~/.claude"))


def _config(home: Path):
    from hermes_cli.config import ConfigStore
    return ConfigStore.for_home(home)


def _setting(home: Path) -> str | None:
    """claude_config_dir as this profile's own file has it; None when it is not there."""
    value = _config(home).read_unbuffered()
    for part in SETTING.split("."):
        value = value.get(part) if isinstance(value, dict) else None
    return value if isinstance(value, str) else None


def _set(home: Path, value: str | None) -> None:
    if not home.is_dir():  # removed meanwhile: saving would bring the profile back
        raise FileNotFoundError(home.name)
    if value is None:
        _config(home).unset_key(SETTING)
    else:
        _config(home).set_key(SETTING, value)


def _has_token(home: Path) -> bool:
    """A long-lived Claude token of the profile's own wins over the setting, though not over a row. Only if there is one."""
    from agent.secret_scope import build_profile_secret_scope, get_secret, reset_secret_scope, set_secret_scope
    with store.scope(home):
        token = set_secret_scope(build_profile_secret_scope(home), profile_home=str(home))
        try:
            return bool(get_secret("CLAUDE_CODE_OAUTH_TOKEN"))
        finally:
            reset_secret_scope(token)


def _known_file() -> Path:
    return store.data_dir() / "claude-folders.json"


def in_use(provider: str, home: Path) -> str:
    """Key of the account this profile answers with, or empty when it has none."""
    row = current(provider, home)
    if row is not None:
        return account_key(row)
    return folder_key(own_folder(home)) if provider == CLAUDE else ""


def folders(pools: list) -> dict[str, tuple[str, str]]:
    """key -> (folder, label) of every Claude Code login any profile uses, the pool-less default included.

    A profile whose setting names another folder leaves Claude Code's own login unused, and still there to go back to."""
    known: dict[str, tuple[str, str]] = {}
    usual = os.path.realpath(os.path.expanduser("~/.claude"))
    for _, home, found in pools:
        for r in found:
            if path := folder(r):
                known.setdefault(folder_key(path), (path, r.label))
        if not found:
            path = own_folder(home)
            known.setdefault(folder_key(path), (path, ""))
            if os.path.isdir(usual):
                known.setdefault(folder_key(usual), (usual, ""))
    for path, label in store.read_json(_known_file(), {}).items():  # those whose rows a change took out of the pool
        if isinstance(label, str) and os.path.isdir(path):
            known.setdefault(folder_key(path), (path, label))
    return known


def rests_until(row) -> float | None:
    """When the rest this plugin gave ends, or None if the row is not resting."""
    if row.last_status != "exhausted" or row.last_error_reason != RESTING:
        return None
    until = _stamp(row.last_error_reset_at) or 0
    return until if until > time.time() else None


def _stamp(value) -> float | None:
    """Seconds since 1970 from what a row may hold: seconds, milliseconds or an ISO date. Read as Hermes reads it."""
    if value is None:
        return None
    try:
        n = float(value)
    except (TypeError, ValueError):
        try:
            return datetime.fromisoformat(str(value).strip()).timestamp()
        except ValueError:
            return None
    if n <= 0 and not isinstance(value, str):
        return None
    return n / 1000 if n > 1e12 else n


BACKOFF = (30, 120, 300)  # seconds, by how many times in a row the provider said "slow down"


def _ends(row, found: list) -> float:
    """When Hermes uses a benched row again. Its rule, repeated here because asking its pool also saves the pool;
    test_a_regra_copiada_e_a_do_hermes compares the two."""
    if (named := _stamp(row.last_error_reset_at)) is not None:
        return named
    since = row.last_status_at
    if not since or not isinstance(since, (int, float)):
        return 0
    extra, code = row.extra or {}, row.last_error_code
    why, alone = extra.get("failure_reason"), sum(r.last_status != "dead" for r in found) <= 1
    if code == 401:
        return since + 300
    if extra.get("cooldown_kind") == "transient":
        times = extra.get("transient_strikes")
        wait = BACKOFF[min(times if isinstance(times, int) and times > 0 else 1, len(BACKOFF)) - 1]
        return since + (min(wait, 60) if alone else wait)
    if code != 402 and (why == "billing_unverified" or (alone and why != "billing")):
        return since + 60
    return since + 3600


def _benched(row, found: list) -> bool:
    return row.last_status == "dead" or (row.last_status == "exhausted" and _ends(row, found) > time.time())


def main(home: Path) -> tuple[set[str], str]:
    """The provider this profile answers with by default, under each name it goes by, and the model it asks for."""
    from hermes_cli.config import load_config
    try:
        with store.scope(home):
            chosen = load_config().get("model")
    except Exception:  # one profile with a broken file must not hide the accounts of all the others
        chosen = None
    if not isinstance(chosen, dict):
        return set(), ""
    from providers import get_provider_profile
    named = str(chosen.get("provider") or "").strip().lower()
    names = {named, getattr(get_provider_profile(named), "name", None) or named}  # "codex" is openai-codex
    return names - {""}, str(chosen.get("default") or "")


def _model(provider: str, home: Path, found: list) -> str | None:
    """The model this profile asks for, or None. It only matters while an account is at the limit of some model."""
    if not any(r.model_cooldowns for r in found):
        return None
    names, model = main(home)
    return model or None if provider in names else None


def _skipped(row, found: list, model: str | None) -> bool:
    """Benched, or at the limit of this model: Hermes passes over both when it picks an account."""
    from agent.credential_pool import model_cooldown_until
    return _benched(row, found) or model_cooldown_until(row, model) is not None


def _first(found: list):
    """With every account benched: the first that can still come back."""
    return next((r for r in found if r.last_status != "dead"), next(iter(found), None))


def shown(provider: str, home: Path, found: list) -> str:
    """in_use() for the screen, worked out from rows already read: loading Hermes' pool tidies it up and saves it."""
    model = _model(provider, home, found)
    row = next((r for r in found if not _skipped(r, found, model)), None) or _first(found)
    if row is not None:
        return account_key(row)
    return folder_key(own_folder(home)) if provider == CLAUDE else ""


def current(provider: str, home: Path):
    """The row Hermes would pick now, by its own rule. All benched: the first in line. No row: None.

    Only on the way to a change: loading the pool lets Hermes clean and save it."""
    model = _model(provider, home, rows(provider, home))
    with store.scope(home):
        pick = _pool(provider, home).peek(model=model)
    return pick or _first(rows(provider, home))


def one_use(provider: str) -> bool:
    """Logins that renew themselves with a token good for one use, so Hermes keeps a single copy, the default's."""
    from providers import get_provider_profile
    return provider in ("openai-codex", "xai-oauth", "nous", "anthropic") or bool(
        getattr(get_provider_profile(provider), "single_use_refresh_token", False))


def owners(provider: str) -> list[tuple[str, Path, list]]:
    """(profile, home, rows) of each pool that is really its own; a profile that inherits the default's is left out.

    Hermes may save in a profile a copy of the default's rows, same ids and all. Of a sign-in it drops the copy the next
    time it loads the pool; of a key it uses the copy from then on. While that copy is equal to the default's it looks
    inherited: a change looks again once the default's rows are different."""
    out: list[tuple[str, Path, list]] = []
    base: list = []
    for name, home in store.profiles():
        found = rows(provider, home)
        if name == "default":
            base = found
        elif provider != CLAUDE:
            if found != base:  # a save between the two readings looks the same as a copy
                base, found = rows(provider, store.root()), rows(provider, home)
            if one_use(provider):
                same = {x for r in base if r.auth_type == "oauth" for x in (r.id, r.refresh_token, r.access_token) if x}
                found = [r for r in found if r.auth_type != "oauth" or same.isdisjoint((r.id, r.refresh_token, r.access_token))]
            if not found or found == base:
                continue
        out.append((name, home, found))
    return out


def uses(provider: str, pools: list) -> dict[str, str]:
    """profile -> key of the account it uses. One without a pool of its own picks among the default's, for its own model."""
    own = {name: found for name, _, found in pools}
    shared = [] if provider == CLAUDE else own.get("default", [])
    return {name: shown(provider, home, own.get(name) or shared) for name, home in store.profiles()}


def snapshot(found: list) -> dict:
    """What undo needs: the order of the rows, and each bench or model limit still running with the time it ends."""
    return {"order": [r.id for r in found],
            "models": {r.id: limits for r in found if (limits := _model_limits(r))},
            "bench": {r.id: [r.last_status, r.last_error_code, r.last_error_reason, _ends(r, found)]
                      for r in found if r.last_status == "exhausted" and _benched(r, found)}}


def _bench(provider: str, home: Path, row_id: str, reason: str, until: float, code: int | None = None) -> None:
    with store.scope(home):
        _pool(provider, home).mark_exhausted_and_rotate(
            status_code=code, credential_id=row_id,
            error_context={"reason": reason, "message": reason, "reset_at": until})


def _model_limits(row) -> dict[str, list]:
    """model -> [when it ends, kind] of the limits this account has on one model only."""
    kinds = row.model_cooldown_kinds or {}
    return {m: [until, kinds.get(m)] for m, until in (row.model_cooldowns or {}).items()
            if type(until) in (int, float) and until > time.time()}


def _give_back_model_limits(provider: str, home: Path, row_id: str, limits: dict[str, list]) -> None:
    """Hermes clears these together with a bench. They return through Hermes too, as it first wrote them."""
    row = next((r for r in rows(provider, home) if r.id == row_id), None)
    for model, (until, kind) in limits.items():
        if row is None or until <= time.time() or model in (row.model_cooldowns or {}):
            continue
        with store.scope(home):
            _pool(provider, home).mark_exhausted_and_rotate(
                status_code=429, credential_id=row_id, model=model,
                failure_reason="model_entitlement" if kind == "entitlement" else "usage_window",
                error_context={"reason": "limit", "message": "limit", "reset_at": until})


def _free(provider: str, home: Path, row_id: str) -> None:
    with store.scope(home):
        _pool(provider, home).reset_status(row_id)


def _put_first(provider: str, home: Path, row_id: str, rest_others: bool) -> None:
    with store.scope(home):
        pool = _pool(provider, home)
        pool.reset_status(row_id)
        if pool.move_entry(row_id, 0) is None:
            raise Refused("account_gone")
        entries = pool.entries()
        key = next(e.runtime_api_key for e in entries if e.id == row_id)
        for e in entries:
            # Hermes benches every row that shares the key, so a second row of the same login is left alone.
            if e.id == row_id or e.runtime_api_key == key or e.last_status == "dead":
                continue
            if rest_others:
                _bench(provider, home, e.id, RESTING, time.time() + NO_END)
            elif rests_until(e):
                pool.reset_status(e.id)


def _add_folder(home: Path, path: str, label: str) -> str:
    from agent.credential_pool import PooledCredential
    row = PooledCredential.from_dict(CLAUDE, {
        "id": uuid.uuid4().hex[:6], "label": label or "Claude Code", "auth_type": "oauth", "priority": 0,
        "source": "manual:claude_config_dir", "base_url": f"process://{CLAUDE}", "login_dir": path,
        "access_token": DIR_PREFIX + path})
    with store.scope(home):
        return _pool(CLAUDE, home).add_entry(row).id


def _drop_folders(home: Path) -> None:
    """Out of the pool, the rows that only point at a login folder. The folder and its login are not touched."""
    if not home.is_dir():
        raise FileNotFoundError(home.name)
    with store.scope(home):
        pool = _pool(CLAUDE, home)
        for n in reversed([n for n, e in enumerate(pool.entries(), start=1) if folder(e)]):
            pool.remove_index(n)


# --- journal -----------------------------------------------------------------

def _journal() -> Path:
    return store.data_dir() / "switch-in-progress.json"


def _journal_copy() -> Path:
    return store.data_dir() / "switch-in-progress.copy.json"


def remember(path: str, label: str) -> None:
    """One more login folder in the list, used by nobody yet. With the lock held.

    An interrupted change gives back the list of before, so it is undone first; one that cannot be yet learns of the folder."""
    with contextlib.suppress(Refused):
        recover()
    store.write_json(_known_file(), {**store.read_json(_known_file(), {}), path: label})
    for p in (_journal(), _journal_copy()):
        if p.exists() and _sound(j := store.read_json(p, {})) and "known" in j:
            store.write_json(p, {**j, "known": {**j["known"], path: label}})


def _sound(j) -> bool:
    return isinstance(j.get("provider"), str) and isinstance(j.get("before"), dict) and all(
        isinstance(b, dict) and isinstance(b.get("order"), list) and isinstance(b.get("bench"), dict)
        and all(isinstance(x, list) and len(x) == 4 and type(x[3]) in (int, float) for x in b["bench"].values())
        and isinstance(b.get("models", {}), dict)
        and all(isinstance(m, dict) and all(isinstance(x, list) and len(x) == 2 and type(x[0]) in (int, float)
                                            for x in m.values()) for m in b.get("models", {}).values())
        and ("set" not in b or (isinstance(b["set"], str) and isinstance(b.get("was"), (str, type(None)))
                                and isinstance(b.get("rows"), list) and all(isinstance(r, dict) for r in b["rows"])))
        for b in j["before"].values()) and isinstance(j.get("known", {}), dict)


def _close_journal() -> None:
    _journal_copy().unlink(missing_ok=True)
    _journal().unlink(missing_ok=True)


def pending() -> bool:
    return _journal().exists() or _journal_copy().exists()


def _restore(provider: str, home: Path, before: dict) -> None:
    """Back to the order and bench of before. A row that Hermes or the user removed meanwhile stays removed."""
    known = set(before["order"])
    if "set" in before:
        _give_back_folders(home, before)
    bench = {row_id: x for row_id, x in before["bench"].items() if x[3] > time.time()}
    with store.scope(home):
        pool = _pool(provider, home)
        if "set" not in before:
            for n in reversed([n for n, e in enumerate(pool.entries(), start=1) if e.id not in known and folder(e)]):
                pool.remove_index(n)  # only a folder reference this switch added: the login itself is not touched
        for place, row_id in enumerate(before["order"]):
            pool.move_entry(row_id, place)
        for e in pool.entries():
            if rests_until(e) and e.id not in bench:
                pool.reset_status(e.id)
    for row_id, (_, code, reason, until) in bench.items():
        _bench(provider, home, row_id, reason or "limit", until, code)
    for row_id, limits in before.get("models", {}).items():
        _give_back_model_limits(provider, home, row_id, limits)


def _give_back_folders(home: Path, before: dict) -> None:
    """The rows first: while they are there, the setting decides nothing."""
    from agent.credential_pool import PooledCredential
    with store.scope(home):
        pool = _pool(CLAUDE, home)
        there = {e.id for e in pool.entries()} | {folder(e) for e in pool.entries()}
        for r in (PooledCredential.from_dict(CLAUDE, x) for x in before["rows"]):
            if there.isdisjoint((r.id, folder(r))):
                pool.add_entry(r)
    if before["was"] != before["set"] and _setting(home) == before["set"]:  # changed by hand meanwhile: it stays
        _set(home, before["was"])


def recover() -> str:
    """A switch that died half way (crash, restart) goes back whole: "recovered", or empty when there was none.

    "recover_lost": both copies of the journal are damaged. They are set aside and the user is told."""
    if not pending():
        return ""
    # No journal, only its copy: it stopped before the first profile. "done": only the clean-up was missing.
    if not _journal().exists() or store.read_json(_journal(), {}).get("done") is True:
        _close_journal()
        return ""
    j = next((x for x in (store.read_json(p, {}) for p in (_journal(), _journal_copy())) if _sound(x)), None)
    if j is None:
        for p in (_journal(), _journal_copy()):
            with contextlib.suppress(FileNotFoundError):
                os.replace(p, p.with_suffix(".damaged"))
        return "recover_lost"
    homes = dict(store.profiles())
    failed = []
    # The default last: Hermes may have dropped a profile's copy meanwhile, and its order would land on the default's.
    for name, before in reversed(j["before"].items()):
        if name in homes:
            try:
                _restore(j["provider"], homes[name], before)
            except Exception:
                failed.append(name)
    if "known" in j:
        store.write_json(_known_file(), j["known"])
    if failed:  # the journal stays: the next opening tries again
        raise Refused("recover_failed", profiles=", ".join(failed))
    _close_journal()
    return "recovered"


# --- actions (call with store.lock() held) ------------------------------------

def _copies(provider: str, seen: list) -> list[tuple[str, Path, list]]:
    """The pools that only now stand out: they were equal to the default's rows, which have just changed."""
    names = {name for name, _, _ in seen}
    return [x for x in owners(provider) if x[0] not in names]


def switch(provider: str, key: str, rest_others: bool = True) -> dict:
    """Every profile uses this account from its next message on. All of them, or none."""
    recover()
    pools = owners(provider)
    known = folders(pools) if provider == CLAUDE else {}
    if key not in known and not any(account_key(r) == key for _, _, found in pools for r in found):
        raise Refused("account_gone")
    path, apart, plan = known.get(key, ("",))[0], [], []
    if not path and not any(account_key(r) == key for name, _, found in pools if name == "default" for r in found):
        raise Refused("own_login")  # a login only some profile has: the others cannot use it
    if path and not os.path.isdir(path):
        raise Refused("signed_out")
    for name, home, found in pools:
        row = next((r for r in found if account_key(r) == key), None)
        if row is None and not path:
            apart.append(name)  # a login of its own: only the user can sign that profile in to this account
            continue
        if not path and row.last_status == "dead":  # only a new sign-in brings it back
            if name == "default":
                raise Refused("signed_out")
            apart.append(name)  # its own copy of the login is the one that ended
            continue
        plan.append((name, home, found, row.id if row else None))
    before = {name: snapshot(found) for name, _, found, _ in plan}
    # By the setting, unless something would win over it or Hermes is to change account by itself.
    by_setting = bool(path) and rest_others and all(folder(r) for _, _, found in pools for r in found) and not any(
        _has_token(home) for _, home, _ in pools)
    more = {"known": store.read_json(_known_file(), {})} if path else {}
    if by_setting:
        for name, home, found, _ in plan:
            try:
                before[name] |= {"set": path, "was": _setting(home), "rows": [r.to_dict() for r in found]}
            except Exception as error:
                raise Refused("config_unreadable", profiles=name) from error

    def note() -> None:
        for p in (_journal_copy(), _journal()):
            store.write_json(p, {"provider": provider, "before": before, **more})
    note()
    try:
        if path:  # with every row back in the pool there is nothing left to remember
            store.write_json(_known_file(), dict(known.values()) if by_setting else {})
        if by_setting:
            for name, home, _, _ in plan:
                if before[name]["was"] != path:
                    _set(home, path)
            for _, home, found, _ in plan:
                if found:
                    _drop_folders(home)
        for name, home, found, row_id in () if by_setting else plan:
            row_id = row_id or _add_folder(home, *known[key])
            # The default profile lists every account, so none is lost from sight; the others get what they may use.
            for other, (at, label) in known.items():
                if other != key and (name == "default" or not rest_others) and other not in map(account_key, found):
                    _add_folder(home, at, label)
            _put_first(provider, home, row_id, rest_others)
        if copies := _copies(provider, pools):
            before |= {name: snapshot(found) for name, _, found in copies}
            note()
            for _, home, found in copies:
                _put_first(provider, home, next(r.id for r in found if account_key(r) == key), rest_others)
        wrong = [name for name, home, *_ in (*plan, *copies) if in_use(provider, home) != key]
        if wrong:
            raise Refused("not_confirmed", profiles=", ".join(wrong))
        store.write_json(_journal(), {"done": True})  # from here on, a crash does not undo it
    except Exception as error:
        try:
            if recover() != "recovered":
                raise Refused("recover_failed", profiles=", ".join(before))
        except Refused as stuck:
            raise stuck from error
        if isinstance(error, Refused):
            raise
        raise Refused("switch_failed", cause=type(error).__name__) from error
    with contextlib.suppress(OSError):
        _close_journal()
    return {"changed": len(store.profiles()) - len(apart), "apart": apart}


def rest(provider: str, key: str, until: float | None) -> None:
    """Keep an account out of use until *until*, or bring it back with None. Never the one in use."""
    now = time.time()
    if until is not None and not now < until <= now + NO_END:  # NaN and infinity fail here too
        raise Refused("rest_past")
    recover()
    pools = owners(provider)
    hits = [(home, row) for _, home, found in pools for row in found if account_key(row) == key]
    if not hits:
        raise Refused("account_gone")
    hits = [(home, row) for home, row in hits if row.last_status != "dead"]
    if not hits:
        raise Refused("signed_out")
    if until is not None and key in uses(provider, pools).values():
        raise Refused("rest_in_use")  # asked of every profile before the first one changes
    for home, row in hits:
        _rest_one(provider, home, row, until)
    for _, home, found in _copies(provider, pools):
        for row in found:
            if account_key(row) == key and row.last_status != "dead":
                _rest_one(provider, home, row, until)


def _rest_one(provider: str, home: Path, row, until: float | None) -> None:
    if until is not None:
        _bench(provider, home, row.id, RESTING, until)
    elif rests_until(row):  # the rest given here, never a limit Hermes is waiting out
        _free(provider, home, row.id)
        _give_back_model_limits(provider, home, row.id, _model_limits(row))
