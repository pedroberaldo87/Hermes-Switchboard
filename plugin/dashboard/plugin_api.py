"""The panel's routes, under /api/plugins/hermes-switchboard/. No answer carries a credential."""
from __future__ import annotations

import importlib
import importlib.util
import logging
import sys
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

from fastapi import APIRouter
from pydantic import BaseModel

_PACKAGE = "hermes_switchboard_engine"


def _load():
    """Load the engine fresh each time Hermes reloads this file, so an update needs no restart."""
    folder = Path(__file__).resolve().parent / "engine"
    for name in [n for n in sys.modules if n == _PACKAGE or n.startswith(_PACKAGE + ".")]:
        del sys.modules[name]
    spec = importlib.util.spec_from_file_location(_PACKAGE, folder / "__init__.py", submodule_search_locations=[str(folder)])
    package = importlib.util.module_from_spec(spec)
    sys.modules[_PACKAGE] = package
    spec.loader.exec_module(package)
    return [importlib.import_module(f"{_PACKAGE}.{n}") for n in (
        "store", "pool", "limits", "who", "accounts", "spend", "signin", "auto")]


store, pool, limits, who, accounts, spend, signin, auto = _load()
router = APIRouter()
_log = logging.getLogger(store.PLUGIN_ID)


def _answer(do) -> dict:
    try:
        return {"ok": True, **(do() or {})}
    except store.Refused as r:
        return {"ok": False, "error": {"key": r.key, **r.values}}
    except (ImportError, AttributeError) as e:  # something this Hermes no longer has, or does not have yet
        _log.warning("not made for this Hermes: %s", type(e).__name__)
        return {"ok": False, "error": {"key": "other_hermes"}}
    except Exception as e:
        _log.warning("failed: %s", type(e).__name__)  # never the text: it can quote a credential
        return {"ok": False, "error": {"key": "unexpected", "cause": type(e).__name__}}


def _locked(do):
    def run():
        with store.lock():
            return do()
    return run


@router.get("/state")
def state():
    def do():
        notice = None
        if pool.pending():
            try:
                with store.lock():
                    done = pool.recover()
                    notice = {"key": done} if done else None
            except store.Refused as r:  # recovery never hides the accounts
                notice = {"key": r.key, **r.values}
        return {"providers": accounts.state(), "sign_in": signin.status(), "notice": notice}
    return _answer(do)


def _machine() -> dict:
    return {"name": store.machine(), "profiles": len(store.profiles())}


@router.get("/look")
def look():
    """The accounts of a machine beside the others. It changes nothing: "pending" says /state has a change to undo."""
    return _answer(lambda: {"providers": accounts.look(), "sign_in": signin.status(), "pending": pool.pending(),
                            "damaged": accounts.damaged(), "machine": _machine()})


@router.get("/stuck")
def stuck():
    """All a machine's tab needs. It changes no account: an interrupted change is undone by /state, where the user is looking."""
    return _answer(lambda: {"stuck": accounts.stuck(), "machine": _machine(), "changes": auto.changes()})


@router.get("/limits")
def read_limits(provider: str, account: str, now: bool = False):
    return _answer(lambda: limits.read(provider, account, now))


@router.get("/spend")
def read_spend(provider: str, days: int = 7):
    return _answer(lambda: {"profiles": spend.by_profile(provider, max(1, min(days, 90)))})


class Account(BaseModel):
    provider: str
    account: str


class Use(Account):
    auto: bool = False


class Rest(Account):
    until: float | None = None


class Name(Account):
    name: str = ""


class Auto(BaseModel):
    provider: str
    on: bool
    limit: int = auto.LIMIT
    back: bool = False
    order: list[str] = []
    skip: list[str] = []


class SignIn(BaseModel):
    provider: str
    account: str = ""


class Code(BaseModel):
    code: str


@router.post("/use")
def use(body: Use):
    def do():
        limits.refuse_signed_out(body.provider, body.account)
        with store.lock():
            return auto.use(body.provider, body.account, rest_others=not body.auto)
    return _answer(do)


@router.post("/rest")
def rest(body: Rest):
    def do():
        pool.rest(body.provider, body.account, body.until)
        if body.until is None:
            auto.woken(body.provider, body.account)
    return _answer(_locked(do))


@router.post("/name")
def name(body: Name):
    return _answer(_locked(lambda: accounts.rename(body.provider, body.account, body.name)))


@router.post("/auto")
def by_itself(body: Auto):
    return _answer(_locked(lambda: {"change": auto.save(**body.model_dump())}))


@router.post("/sign-in")
def sign_in(body: SignIn):
    return _answer(lambda: {"sign_in": signin.start(body.provider, body.account)})


@router.post("/sign-in/code")
def sign_in_code(body: Code):
    return _answer(lambda: {"sign_in": signin.submit(body.code)})


@router.post("/sign-in/cancel")
def sign_in_cancel():
    return _answer(lambda: {"sign_in": signin.cancel()})


def serve(path: str, body: dict | None = None) -> dict:
    """The same routes for a Desktop connected to another machine: it reaches this one through Hermes' own gateway."""
    try:
        at = urlsplit(str(path))
    except ValueError:
        return {"ok": False, "error": {"key": "no_plugin"}}
    ask = dict(parse_qsl(at.query))
    routes = {
        "/state": state, "/look": look, "/stuck": stuck, "/sign-in/cancel": sign_in_cancel,
        "/limits": lambda: read_limits(ask["provider"], ask["account"], ask.get("now") == "true"),
        "/spend": lambda: read_spend(ask["provider"]),
        "/use": lambda: use(Use(**(body or {}))), "/rest": lambda: rest(Rest(**(body or {}))),
        "/name": lambda: name(Name(**(body or {}))), "/sign-in": lambda: sign_in(SignIn(**(body or {}))),
        "/auto": lambda: by_itself(Auto(**(body or {}))),
        "/sign-in/code": lambda: sign_in_code(Code(**(body or {}))),
    }
    if at.path not in routes:
        return {"ok": False, "error": {"key": "no_plugin"}}
    if not isinstance(body, dict | None):
        return {"ok": False, "error": {"key": "unexpected", "cause": "request"}}
    try:
        return routes[at.path]()
    except (KeyError, ValueError):  # a request with a field missing or of another type
        return {"ok": False, "error": {"key": "unexpected", "cause": "request"}}
