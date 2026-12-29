"""Folders, the one-switch-at-a-time lock and the plugin's own small files. None of them ever holds a credential."""
from __future__ import annotations

import contextlib
import functools
import json
import os
import socket
import subprocess
import sys
import uuid
from pathlib import Path

PLUGIN_ID = "hermes-switchboard"


class Refused(Exception):
    """Why something was not done: a text key and its values. Never carries a credential."""

    def __init__(self, key: str, **values):
        super().__init__(key)
        self.key, self.values = key, values


def root() -> Path:
    from hermes_constants import get_default_hermes_root
    return Path(get_default_hermes_root())


# Shared runtime settings only. Network settings belong to sign-in, not offline commands.
PASSED = frozenset("PATH HOME LANG LC_ALL LC_CTYPE LC_MESSAGES TMPDIR".split())
if sys.platform == "win32":
    PASSED |= {"SYSTEMROOT", "WINDIR", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "TEMP", "TMP"}
PROXY = frozenset("HTTP_PROXY HTTPS_PROXY ALL_PROXY NO_PROXY".split())
NETWORK = PROXY | {k.lower() for k in PROXY} | {"SSL_CERT_FILE", "SSL_CERT_DIR"}


def small_env(*, network: bool = False, claude: bool = False) -> dict[str, str]:
    names = PASSED | NETWORK if network else PASSED
    if claude and network:
        names = names | {"NODE_EXTRA_CA_CERTS"}
    out = {k: os.environ[k] for k in names if k in os.environ}
    if claude:
        out["DISABLE_AUTOUPDATER"] = "1"
    return out


@functools.lru_cache(maxsize=1)
def machine() -> str:
    """The name its owner knows this computer by: the one in macOS settings, or the network name elsewhere."""
    if sys.platform == "darwin":
        with contextlib.suppress(OSError, subprocess.SubprocessError):
            ask = subprocess.run(["/usr/sbin/scutil", "--get", "ComputerName"], env={}, capture_output=True, text=True,
                                 timeout=3)
            name = ask.stdout.strip()
            if name:
                return name[:60]
    return socket.gethostname().split(".")[0][:60]


def profiles() -> list[tuple[str, Path]]:
    """(name, home): the default profile first, then every named one that has a config."""
    base = root()
    named = base / "profiles"
    found = sorted(p for p in named.iterdir() if (p / "config.yaml").is_file()) if named.is_dir() else []
    return [("default", base)] + [(p.name, p) for p in found]


@contextlib.contextmanager
def scope(home: Path):
    """Run Hermes' own calls as this profile."""
    from hermes_constants import reset_hermes_home_override, set_hermes_home_override
    token = set_hermes_home_override(str(home))
    try:
        yield
    finally:
        reset_hermes_home_override(token)


@contextlib.contextmanager
def signed(home: Path):
    """scope(), with the settings a provider may read there: a Hermes that serves many profiles refuses to answer without
    them, and outside a chat nobody has put them in place."""
    from agent.secret_scope import build_profile_secret_scope, reset_secret_scope, set_secret_scope
    with scope(home):
        token = set_secret_scope(build_profile_secret_scope(home), profile_home=str(home))
        try:
            yield
        finally:
            reset_secret_scope(token)


def data_dir() -> Path:
    p = root() / "plugin-data" / PLUGIN_ID
    p.mkdir(parents=True, exist_ok=True)
    with contextlib.suppress(OSError):
        os.chmod(p, 0o700)
    return p


def write_json(path: Path, data) -> None:
    """All of it or none of it: a file beside, fsync, then a rename.

    A damaged file is set aside, not written over. One that is there and cannot be read now stops the write: what is
    about to be saved was worked out without it."""
    if damaged(path, type(data)):
        os.replace(path, path.with_suffix(".damaged"))
    tmp = path.with_name(f".{path.name}.{uuid.uuid4().hex[:8]}")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(tmp)
        raise


def damaged(path: Path, shape: type = dict) -> bool:
    """Is there a file here that says nothing? Missing is not damaged."""
    try:
        return not isinstance(json.loads(path.read_text(encoding="utf-8")), shape)
    except FileNotFoundError:
        return False
    except ValueError:
        return True


def read_json(path: Path, default):
    """The file's content, or *default* when it is missing, unreadable or of another shape."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default
    return data if isinstance(data, type(default)) else default


def try_lock(fd: int) -> bool:
    try:
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return False
    return True


@contextlib.contextmanager
def lock():
    """One change at a time, across threads and processes. The second one is refused, it does not wait."""
    fd = os.open(data_dir() / "switch.lock", os.O_RDWR | os.O_CREAT, 0o600)
    try:
        if not try_lock(fd):
            raise Refused("busy")
        yield
    finally:
        os.close(fd)
