"""Accounts: every subscription's limits, and one click to change account in all profiles.

The screen lives in desktop/ and the routes in dashboard/. Here there are the /accounts chat command and the door a
Desktop uses for a machine other than the one it is talking to: the same routes, over Hermes' own gateway.
"""
import importlib.util
import logging
import sys
import threading
from pathlib import Path


def _part(file: str):
    name = f"hermes_switchboard_{Path(file).stem}"
    spec = importlib.util.spec_from_file_location(name, Path(__file__).resolve().parent / file)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def register(ctx):
    routes = []  # loaded at the first call, once

    loading, stop = threading.Lock(), threading.Event()

    def engine():
        with loading:
            if not routes:
                routes.append(_part("dashboard/plugin_api.py"))
        return routes[0]

    def call(params, **_):
        return engine().serve(params.get("path", ""), params.get("body"))

    def watch():
        while not stop.wait(60):  # a command that comes and goes watches nothing
            try:
                engine().auto.watch(stop)
            except Exception as e:  # tried again: the automatic change must not end in silence
                logging.getLogger("hermes-switchboard").warning("the automatic change did not start: %s", type(e).__name__)

    def accounts(raw_args=""):
        engine()  # the command answers with the same engine as the screen
        return _part("command.py").run(raw_args)
    threading.Thread(target=watch, daemon=True, name="hermes-switchboard-auto").start()
    ctx.on_unload(stop.set)
    ctx.register_rpc("call", call)
    ctx.register_command("accounts", accounts,
                         description="Subscription limits, and which account every profile uses", args_hint="[use N | release]")
