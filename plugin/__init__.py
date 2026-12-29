"""Accounts: every subscription's limits, and one click to change account in all profiles.

The screen lives in desktop/ and the routes in dashboard/. Here there are the /accounts chat command and the door a
Desktop uses for a machine other than the one it is talking to: the same routes, over Hermes' own gateway.

With the automatic change on, a message Claude refuses for a spent limit goes again from the next account: the middleware
sees the refusal and changes account, and Hermes itself retries. What is in the message is neither read nor kept.
"""
import importlib.util
import logging
import os
import sys
import threading
import types
from pathlib import Path


log = logging.getLogger("hermes-switchboard")
PROVIDER = "claude-subscription-directsdk-experimental"
MOVED = "_hermes_switchboard_moved"


def _part(file: str):
    name = f"hermes_switchboard_{Path(file).stem}"
    spec = importlib.util.spec_from_file_location(name, Path(__file__).resolve().parent / file)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _shared():
    """The engine, once for every profile of this process that has the plugin on, and again when its files change."""
    folder = Path(__file__).resolve().parent / "dashboard"
    stamp = (str(folder), max(f.stat().st_mtime_ns for f in folder.rglob("*.py")))
    with _LOADING:
        have = sys.modules.get("hermes_switchboard_plugin_api")
        if getattr(have, "STAMP", None) != stamp:
            have = _part("dashboard/plugin_api.py")
            have.STAMP = stamp
        return have


# Each profile gets its own copy of this file, so the lock lives where all of them meet.
_LOADING = sys.modules.setdefault("hermes_switchboard_lock", types.ModuleType("hermes_switchboard_lock")).__dict__.setdefault(
    "lock", threading.Lock())


def register(ctx):
    routes = []  # loaded at the first call, once

    loading, stop = threading.Lock(), threading.Event()

    def engine():
        with loading:
            if not routes:
                routes.append(_shared())
        return routes[0]

    def send(request, next_call, provider="", **_):
        account = ""
        if provider == PROVIDER:
            try:
                account = engine().auto.using(provider)
            except Exception as e:  # nothing here may stop a message
                log.warning("not watching this message: %s", type(e).__name__)
        try:
            return next_call(request)
        except Exception as e:
            error = getattr(e, "original", e)
            if account:
                try:
                    if engine().auto.refused(provider, account, error):
                        setattr(error, MOVED, True)
                except Exception as x:  # the refusal goes up as it came
                    log.warning("did not change after a refusal: %s", type(x).__name__)
            raise

    def classify(error=None, **_):
        if getattr(error, MOVED, False):  # the same model on the new account, before any other provider
            return {"reason": "rate_limit", "retryable": True, "should_rotate_credential": False, "should_fallback": False}
        return None

    def call(params, **_):
        return engine().serve(params.get("path", ""), params.get("body"))

    def watch():
        while not stop.wait(60):  # a command that comes and goes watches nothing
            try:
                engine().auto.watch(stop)
            except Exception as e:  # tried again: the automatic change must not end in silence
                log.warning("the automatic change did not start: %s", type(e).__name__)

    def accounts(raw_args=""):
        engine()  # the command answers with the same engine as the screen
        return _part("command.py").run(raw_args)
    threading.Thread(target=watch, daemon=True, name="hermes-switchboard-auto").start()
    ctx.on_unload(stop.set)
    ctx.register_rpc("call", call)
    # With plugins.isolation: host this runs in another process, and an error that crosses it reaches Hermes without its
    # details. Standing in the way of every message would then do harm, and no good.
    if os.environ.get("HERMES_PLUGIN_HOST_PROCESS") != "1":
        ctx.register_middleware("llm_execution", send)
        ctx.register_hook("transform_api_error_classification", classify)
    ctx.register_command("accounts", accounts,
                         description="Subscription limits, and which account every profile uses", args_hint="[use N | release]")
