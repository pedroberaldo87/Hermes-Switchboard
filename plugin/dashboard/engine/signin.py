"""One more account, signed in by its own program: the panel runs it, relays its page and, for Claude, the code back.

The plugin sees no token. Hermes stores a login in its own pool, where it only goes to rest until it is chosen. Claude Code
keeps its login in a folder, and the folder joins the list of accounts: no profile uses it until it is chosen.
"""
from __future__ import annotations

import contextlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time

from . import accounts, limits, pool, store, who
from .store import Refused

LIMIT_S = 15 * 60
GOING = ("opening", "waiting", "checking")
SHOWN = ("provider", "phase", "url", "code", "message", "account", "again", "name")
_ANSI = re.compile(r"\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b\[[0-9;?]*[A-Za-z]")
_URL = re.compile(r"https://[^\s'\"<>]+")
_ASIDE = re.compile(r"\b(portal|docs|documentation|help|ssh)\b", re.I)  # said before an address that is not the sign-in page
_CODE = re.compile(r"\bcode:\s*([A-Z0-9][A-Z0-9-]{5,})$|^([A-Z0-9]{4,}(?:-[A-Z0-9]{4,})+)$")
_starting = threading.Lock()
_now: dict | None = None


def _public(s: dict | None) -> dict:
    return {"phase": "none"} if s is None else {k: s[k] for k in SHOWN}


def status() -> dict:
    return _public(_now)


def command(provider: str) -> list[str]:
    if provider == pool.CLAUDE:
        program = who.cli()
        if not program:
            raise Refused("no_claude")
        if who.locked():
            raise Refused("keychain_locked")
        return [program, "auth", "login"]
    # HERMES_HOME alone still lets the CLI follow a saved active_profile.
    return [sys.executable, "-m", "hermes_cli.main", "--profile", "default",
            "auth", "add", provider, "--type", "oauth", "--no-browser"]


def start(provider: str, account: str = "") -> dict:
    """*account*: sign in again to a Claude account of the list. Empty, or for any other provider: one more account."""
    global _now
    joins = {p: join for p, _, join in accounts.KNOWN}
    if joins.get(provider) not in ("code", "page"):
        raise Refused("no_sign_in_here")
    folder = ""
    if account and joins[provider] == "page":
        folder = pool.folders(pool.owners(provider)).get(account, ("",))[0]
        if not folder:
            raise Refused("account_gone")
    line = command(provider)
    with _starting:
        if _now and _now["phase"] in GOING:
            raise Refused("sign_in_open")
        _sweep()
        s = _now = {"provider": provider, "phase": "opening", "url": None, "code": None, "message": "", "cancelled": False,
                    "proc": None, "account": "", "folder": folder, "line": line, "again": bool(folder), "name": ""}
    todo = _claude if joins[provider] == "page" else _hermes
    threading.Thread(target=_run, args=(s, todo), daemon=True, name=f"{store.PLUGIN_ID}-sign-in").start()
    return _public(s)


def submit(code: str) -> dict:
    """The code the page gave the user, handed to the program that asked for it. It is neither kept nor written down."""
    s = _now
    code = code.strip()
    with _starting:
        if not s or s["phase"] != "waiting" or s["provider"] != pool.CLAUDE or s["proc"].poll() is not None:
            raise Refused("sign_in_closed")
        if not code or len(code) > 4000 or not code.isprintable():
            raise Refused("bad_code")
        s["phase"] = "checking"
    try:
        s["proc"].stdin.write(code + "\n")
        s["proc"].stdin.flush()
    except OSError as error:
        raise Refused("sign_in_closed") from error
    return _public(s)


def cancel() -> dict:
    s = _now
    if s and s["phase"] in GOING:
        s.update(phase="cancelled", cancelled=True, url=None, code=None)
        if s["proc"] is not None and s["proc"].poll() is None:
            s["proc"].terminate()
    return _public(s)


def _read(s: dict, stream) -> None:
    label = ""
    for line in stream:
        line = _ANSI.sub("", line).strip()
        m = _URL.search(line)
        if not line or (m and _ASIDE.search(line[:m.start()])):
            continue
        if s["code"] is None and s["phase"] in ("opening", "waiting"):
            if m:
                s["url"] = m.group(0)
            elif s["url"] and (m := _CODE.search(f"{label} {line}" if label.endswith("code:") else line)):
                s["code"] = m.group(1) or m.group(2)
        label = line
        if s["url"] and s["phase"] == "opening":
            s["phase"] = "waiting"


def _wait(s: dict, env: dict, folder: str = "", **more) -> int | None:
    """Run the program to its end. Its exit code, or None when the user gave up or the time was over.

    *folder*: made for this sign-in. It is written down, so that one left behind by a restart can be cleaned up."""
    p = s["proc"] = subprocess.Popen(s["line"], env=env, text=True, encoding="utf-8", errors="replace", bufsize=1,
                                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **more)
    if folder:
        store.write_json(_open_file(), {"folder": folder, "host": os.getpid(), "child": p.pid})
    if s["cancelled"]:  # between the start and here
        p.terminate()
    threading.Thread(target=_read, args=(s, p.stdout), daemon=True).start()
    until = time.time() + LIMIT_S
    while p.poll() is None and time.time() < until and not s["cancelled"]:
        time.sleep(0.2)
    if p.poll() is None:
        with contextlib.suppress(subprocess.TimeoutExpired):
            p.wait(timeout=3)
    if p.poll() is None:
        p.kill()
        p.wait()
        return None
    return None if s["cancelled"] else p.returncode


def _run(s: dict, todo) -> None:
    try:
        todo(s)
        if not s["cancelled"]:
            s.update(phase="done", url=None, code=None)
    except Exception as e:
        if not s["cancelled"]:
            s.update(phase="error", url=None, code=None, message=e.key if isinstance(e, Refused) else "sign_in_failed")


def _hermes(s: dict) -> None:
    provider, home = s["provider"], store.root()
    before = {r.id for r in pool.rows(provider, home)}
    chosen = pool.in_use(provider, home)
    # The desktop bundle runs a standalone Python. Resolve its two import roots from
    # loaded modules, never from the requesting profile's PYTHONPATH or working directory.
    import fastapi
    import hermes_constants
    runtime = [os.path.dirname(hermes_constants.__file__), os.path.dirname(os.path.dirname(fastapi.__file__))]
    if any(not os.path.isabs(p) or os.pathsep in p for p in runtime):
        raise Refused("sign_in_failed")
    env = {**store.small_env(network=True), "HERMES_HOME": str(home),
           "PYTHONUNBUFFERED": "1", "PYTHONPATH": os.pathsep.join(runtime)}
    ended = _wait(s, env, stdin=subprocess.DEVNULL, cwd=runtime[0])
    if s["cancelled"]:
        return
    new = [r for r in pool.rows(provider, home) if r.id not in before]
    if ended != 0 or not new:
        raise Refused("sign_in_failed")
    if chosen:  # a new account waits its turn: it is used only when the user chooses it
        with store.lock():
            for r in new:
                if pool.account_key(r) != chosen:
                    pool._bench(provider, home, r.id, pool.RESTING, time.time() + pool.NO_END)
    s["account"] = pool.account_key(new[0])


def _open_file():
    return store.data_dir() / "sign-in.json"


def _alive(pid) -> bool:
    try:
        import psutil
        return psutil.pid_exists(int(pid))
    except Exception:  # not known: the folder waits for another time
        return True


def _drop(folder: str) -> None:
    """A folder no account came out of. Its login, if there is one, is not all in there: on a Mac part is in the Keychain."""
    said = who.claude(folder, now=True)
    if said and said["in"]:
        who.sign_out(folder)
    shutil.rmtree(folder, ignore_errors=True)


def _sweep() -> None:
    """What a sign-in left behind when Hermes was closed in the middle of it."""
    left = store.read_json(_open_file(), {})
    folder = str(left.get("folder") or "")
    if not left or _alive(left.get("child")) or (left.get("host") != os.getpid() and _alive(left.get("host"))):
        return
    inside = os.path.realpath(store.root() / "cli-logins" / pool.CLAUDE) + os.sep
    if folder.startswith(inside) and folder not in {path for path, _ in pool.folders(pool.owners(pool.CLAUDE)).values()}:
        _drop(folder)
    _open_file().unlink(missing_ok=True)


def _owner(folder: str) -> str:
    """Whose login this folder is for: the last one seen in it or, before any was, the e-mail Hermes wrote down.

    A name the user chose does not say it, even one that looks like an e-mail."""
    if whose := who.owner(folder):
        return whose
    key = pool.folder_key(folder)
    listed = next((b["accounts"] for b in accounts.state() if b["id"] == pool.CLAUDE), [])
    return next((who.mark(a["email"]) for a in listed if a["id"] == key), "")


def _taken(email: str, folder: str) -> bool:
    """Is this person already signed in here, in another folder?"""
    others = [who.claude(path) for path, _ in pool.folders(pool.owners(pool.CLAUDE)).values() if path != folder]
    return bool(email) and any(x and x["in"] and x["email"].lower() == email.lower() for x in others)


def _claude(s: dict) -> None:
    folder, made = s["folder"], not s["folder"]
    whose = ""
    if made:
        place = store.root() / "cli-logins" / pool.CLAUDE  # where Hermes keeps the folders of its own Accounts screen
        place.mkdir(parents=True, exist_ok=True)
        folder = os.path.realpath(tempfile.mkdtemp(prefix="account-", dir=place))
    else:
        said = who.claude(folder, now=True)
        if said is None:  # nobody can tell whether a good login is there
            raise Refused("sign_in_failed")
        if said["in"] and not limits.refused_now(pool.CLAUDE, pool.folder_key(folder)):
            raise Refused("still_in")
        whose = who.mark(said["email"]) if said["email"] else _owner(folder)
    joined = False
    try:
        # The page opens where the user is, not on the machine that signs in.
        nothing = shutil.which("true")
        ended = _wait(s, {**who.env(folder, network=True), **({"BROWSER": nothing} if nothing else {})}, folder if made else "",
                      stdin=subprocess.PIPE, cwd=store.data_dir())
        said = who.claude(folder, now=True) or who.claude(folder, now=True)
        unsure = said is None  # signed in or not, and as whom: Claude Code did not say
        said = said or {"in": False, "email": ""}
        # Profiles may already be on this folder: a login of somebody else does not stay in it, not even after a cancel.
        other = bool(not made and whose and said["email"] and who.mark(said["email"]) != whose)
        twice = said["in"] and not other and (made or not whose) and _taken(said["email"], folder)
        if not made:
            limits.forget(pool.CLAUDE, pool.folder_key(folder))
        if not made and (other or twice):
            out = who.sign_out(folder)
            who.remember(folder, whose)
            if not out:
                s["cancelled"] = False  # the user has to know, even after giving up
                raise Refused("other_stays")
        if s["cancelled"]:
            return
        if other:
            raise Refused("other_account")
        if ended != 0:
            raise Refused("code_refused" if s["phase"] == "checking" else "sign_in_failed")
        if unsure:  # the sign-in ended well, so it stays: the user is told to look at whose it is
            raise Refused("sign_in_failed" if made else "not_sure")
        if not said["in"]:
            raise Refused("no_plan")
        if twice:
            raise Refused("already_here")
        _keep(folder, said["email"], made)
        s["account"], s["name"], joined = pool.folder_key(folder), said["email"], True
    finally:
        if made:
            if not joined:
                _drop(folder)
            _open_file().unlink(missing_ok=True)


def _keep(folder: str, email: str, made: bool) -> None:
    key = pool.folder_key(folder)
    for left in range(40, -1, -1):  # a change of account may be running: the sign-in is done and must not be lost to it
        try:
            with store.lock():
                if made:
                    pool.remember(folder, email)
                accounts.forget_mail(pool.CLAUDE, key, email)
            break
        except Refused as r:
            if r.key != "busy" or not left:
                raise
            time.sleep(0.5)
    who.remember(folder, who.mark(email))
    limits.forget(pool.CLAUDE, key)
