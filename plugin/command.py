"""/accounts, in any chat Hermes answers: see the limits and change account. `/accounts use 2` is the button."""
from __future__ import annotations

import importlib
import importlib.util
import re
import sys
import time
from pathlib import Path

TEXT = {
    "en": {"none": "No subscription account is signed in to Hermes.", "use": "in use", "out": "signed out", "rest": "resting",
           "left": "{n}% used",
           "alarm": "⚠️ Without quota: {names}. They use {name}, which reached its limit{back}.",
           "go": "To move everyone to {name}: /accounts use {n}", "nogo": "No other account has quota now.",
           "resets": "renews {when}", "noread": "no reading now", "how": "To change: /accounts use N",
           "bad": "There is no account {n}. Send /accounts to see the numbers.", "already": "{name} is already in use.",
           "done": "{name} is in use in {n} profiles.", "apart": "Not changed, they have a login of their own: {names}.",
           "busy": "Another change is running. Try again in a moment.", "failed": "Nothing changed ({why}).",
           "signed_out": "that account is signed out", "locked": "Keychain locked",
           "keychain_locked": "this Hermes cannot reach the Mac's Keychain, where Claude keeps the login",
           "account_gone": "that account is no longer in Hermes",
           "own_login": "only one profile is signed in to that account", "other": "unexpected error",
           "config_unreadable": "a config.yaml cannot be read", "reopen": "Open chats may stay on the old account.",
           "not_confirmed": "some profiles would use another account", "switch_failed": "the change failed and was undone",
           "stuck": "The change failed and could not be undone yet in: {names}. Open Accounts in Hermes.", "account": "Account",
           "moved": "The list changed, so nothing was done. Here it is again:",
           "given": "Done: {names}. Hermes changes account by itself again, so the plugin can be removed.",
           "nothing": "There is nothing to give back.",
           "kept": "Not given back: {names}. Try again in a moment."},
    "pt": {"none": "Nenhuma conta de assinatura está logada no Hermes.", "use": "em uso", "out": "deslogada",
           "rest": "em descanso", "left": "{n}% usado",
           "alarm": "⚠️ Sem limite: {names}. Usam a conta {name}, que esgotou{back}.",
           "go": "Para passar todos para {name}: /accounts use {n}", "nogo": "Nenhuma outra conta tem limite agora.",
           "resets": "renova {when}", "noread": "sem leitura agora",
           "how": "Para trocar: /accounts use N", "bad": "Não existe a conta {n}. Envie /accounts para ver os números.",
           "already": "{name} já está em uso.", "done": "{name} está em uso em {n} perfis.",
           "apart": "Não mudaram, têm login próprio: {names}.", "busy": "Outra troca está em andamento. Tente daqui a pouco.",
           "failed": "Nada mudou ({why}).",
           "signed_out": "essa conta está deslogada", "locked": "Chaves trancadas",
           "keychain_locked": "este Hermes não alcança as Chaves do Mac, onde o Claude guarda o login",
           "account_gone": "essa conta não está mais no Hermes",
           "own_login": "só um perfil está logado nessa conta", "other": "erro inesperado",
           "config_unreadable": "um config.yaml está ilegível", "reopen": "Conversas abertas podem seguir na conta antiga.",
           "not_confirmed": "alguns perfis usariam outra conta", "switch_failed": "a troca falhou e foi desfeita",
           "stuck": "A troca falhou e ainda não foi desfeita em: {names}. Abra Contas no Hermes.", "account": "Conta",
           "moved": "A lista mudou, então nada foi feito. Aqui está ela de novo:",
           "given": "Pronto: {names}. O Hermes volta a trocar de conta sozinho, então o plugin já pode ser removido.",
           "nothing": "Não há nada para devolver.",
           "kept": "Não devolvidas: {names}. Tente de novo daqui a pouco."},
}


def _engine():
    """The engine the routes loaded, under its own name; loaded here when they have not been."""
    name = "hermes_switchboard_engine"
    if name not in sys.modules:
        folder = Path(__file__).resolve().parent / "dashboard" / "engine"
        spec = importlib.util.spec_from_file_location(name, folder / "__init__.py", submodule_search_locations=[str(folder)])
        sys.modules[name] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sys.modules[name])
    return [importlib.import_module(f"{name}.{n}") for n in ("store", "pool", "limits", "accounts", "auto")]


def _words() -> dict:
    from hermes_cli.config import load_config
    chosen = (load_config().get("display") or {}).get("language")
    return TEXT["pt" if str(chosen or "").lower().startswith("pt") else "en"]


def _when(ts: float) -> str:
    return time.strftime("%d/%m %H:%M", time.localtime(ts))


def _mask(text: str) -> str:
    """A chat can be a group or a shared screen, so an e-mail never goes whole; the number tells accounts apart."""
    return re.sub(r"([^\s@])[^\s@]*@[^\s@]+", r"\1•••", text)


def _listed(accounts, w) -> list[tuple[str, str, dict, str]]:
    found = []
    for block in accounts.state():
        for a in block["accounts"]:
            name = _mask(a["name"])
            found.append((block["id"], block["name"], a, name or f"{w['account']} {len(found) + 1}"))
    return found


def _alarm(stuck: list, listed: list, w: dict) -> list[str]:
    lines = []
    at = {(provider, a["id"]): (n, name) for n, (provider, _, a, name) in enumerate(listed, start=1)}
    for s in stuck:
        if (s["provider"], s["account"]) not in at:
            continue
        back = f", {w['resets'].format(when=_when(s['back']))}" if s["back"] else ""
        lines.append(w["alarm"].format(names=", ".join(s["profiles"]), name=at[s["provider"], s["account"]][1], back=back))
        n, name = at.get((s["provider"], s["go"]), (0, ""))
        lines += [w["go"].format(name=name, n=n) if n else w["nogo"], ""]
    return lines


def _release(store, pool, accounts, auto, w: dict) -> str:
    """Before the plugin is removed: no account rests because of it, and Hermes's list has every one of them again."""
    given, kept = [], []
    for block in accounts.state():
        now = accounts.current(block)
        if not now or len(block["accounts"]) < 2:
            continue
        try:
            with store.lock():
                mine = auto.settings(block["id"])
                if mine["on"]:
                    auto.save(block["id"], **{**mine, "on": False})
                pool.switch(block["id"], now["id"], rest_others=False)
            given.append(block["name"])
        except Exception:  # said by name below; the text can quote a credential
            kept.append(block["name"])
    said = [w[k].format(names=", ".join(names)) for k, names in (("given", given), ("kept", kept)) if names]
    return "\n".join(said) or w["nothing"]


def run(raw: str = "") -> str:
    store, pool, limits, accounts, auto = _engine()
    w, words = _words(), raw.split()
    listed = _listed(accounts, w)
    if not listed:
        return w["none"]
    if [x.lower() for x in words] in (["release"], ["devolver"]):
        return _release(store, pool, accounts, auto, w)
    line, seen = [[provider, a["id"]] for provider, _, a, _ in listed], accounts.listed()
    if len(words) == 2 and words[0].lower() in ("use", "usar"):
        if seen and seen != line:  # the number was read in a list that is no longer this one
            return f"{w['moved']}\n\n{run()}"
        if not words[1].isdecimal() or not 1 <= int(words[1]) <= len(listed):
            return w["bad"].format(n=_mask(words[1])[:12])
        provider, _, a, name = listed[int(words[1]) - 1]
        block = next(b for b in accounts.state() if b["id"] == provider)
        try:
            if a["in_use"] and a["profiles"] == block["total"]:
                with store.lock():
                    auto.chosen(provider, a["id"])  # asking for it again is asking to stay
                return w["already"].format(name=name)
            if not a["signed_in"]:
                raise store.Refused("signed_out")
            limits.refuse_signed_out(provider, a["id"])
            with store.lock():
                r = pool.switch(provider, a["id"], rest_others=not block["auto"])
                auto.chosen(provider, a["id"])
        except store.Refused as e:
            return w["busy"] if e.key == "busy" else w["stuck"].format(names=e.values["profiles"]) \
                if e.key == "recover_failed" else w["failed"].format(why=w.get(e.key, w["other"]))
        except Exception as e:
            return w["failed"].format(why=type(e).__name__)  # never the text: it can quote a credential
        said = w["done"].format(name=name, n=r["changed"]) + ("" if block["live"] else "\n" + w["reopen"])
        return said + ("\n" + w["apart"].format(names=", ".join(r["apart"])) if r["apart"] else "")
    accounts.listed(line)
    try:
        alarm = _alarm(accounts.stuck(), listed, w)
    except Exception:  # the list below still answers
        alarm = []
    lines, last = [], ""
    for n, (provider, title, a, name) in enumerate(listed, start=1):
        if title != last:
            lines += ["", f"**{title}**"]
            last = title
        try:
            read = limits.read(provider, a["id"]) if a["signed_in"] else {"windows": [], "signed_out": True}
        except Exception:
            read = {"windows": [], "signed_out": False}
        out = w["locked"] if read.get("locked") else w["out"]
        tag = out if read["signed_out"] else w["use"] if a["in_use"] else w["rest"] if a["rests_until"] else ""
        lines.append(f"{n}. {name}" + (f" ({tag})" if tag else ""))
        shown = [x for x in read["windows"] if x["used"] is not None]
        for x in shown:
            until = f", {w['resets'].format(when=_when(x['resets']))}" if x["resets"] else ""
            lines.append(f"   - {x['label']}: {w['left'].format(n=round(x['used']))}{until}")
        if not shown:
            lines.append(f"   - {w['noread']}")
    return "\n".join([*alarm, *lines[1:], "", w["how"]])
