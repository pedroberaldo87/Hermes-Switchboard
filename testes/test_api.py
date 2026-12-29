"""Rotas, estado, limites, login, nomes, gasto e o comando /accounts. Provedor nenhum é chamado."""
import json
import shutil
import sqlite3
import sys
import time
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest
from conftest import AQUI, le, par
from test_pool import claudes, motor  # noqa: F401
from test_prova_descanso import duas, escolhe, poe, sem_rede  # noqa: F401

CODEX = "openai-codex"


def bloco(api, prov):
    return next(b for b in api.get("/state")["providers"] if b["id"] == prov)


def foto(usado=42.0, motivo=None):
    j = SimpleNamespace(label="Weekly", used_percent=usado, detail=None, scope="account",
                        reset_at=datetime(2027, 1, 1, tzinfo=UTC))
    return SimpleNamespace(plan="Pro", windows=() if usado is None else (j,), unavailable_reason=motivo)


@pytest.fixture
def leitura(monkeypatch):
    import agent.account_usage as au
    pedidos = []

    def falsa(provider, **k):
        pedidos.append((provider, k.get("api_key")))
        return foto()
    monkeypatch.setattr(au, "fetch_account_usage", falsa)
    return pedidos


def test_estado_e_troca_pela_rota(api, duas):  # noqa: F811
    b = bloco(api, CODEX)
    assert {a["name"]: a["in_use"] for a in b["accounts"]} == {"ana": True, "bia": False} and b["auto"] is True
    assert api.post("/use", {"provider": CODEX, "account": "row:id-bia"})["ok"]
    b = bloco(api, CODEX)
    bia = next(a for a in b["accounts"] if a["name"] == "bia")
    assert bia["in_use"] and bia["profiles"] == b["total"] == 4 and b["auto"] is False
    assert next(a for a in b["accounts"] if a["name"] == "ana")["rests_until"]


def test_perfis_sem_fila_usam_a_pasta_padrao_e_nenhuma_e_inventada(api, claudes, casa, motor):  # noqa: F811
    pool, _ = motor
    b = bloco(api, pool.CLAUDE)
    padrao = pool.folder_key(str((casa / ".claude").resolve()))
    assert {a["id"]: a["profiles"] for a in b["accounts"]}[padrao] == 2 and len(b["accounts"]) == 3
    assert not list(casa.glob(".claude-*"))


def test_a_conta_padrao_nao_some_da_lista_depois_da_troca(api, claudes, casa, motor):  # noqa: F811
    pool, _ = motor
    bia = next(a["id"] for a in bloco(api, pool.CLAUDE)["accounts"] if a["name"] == "bia")
    assert api.post("/use", {"provider": pool.CLAUDE, "account": bia})["ok"]
    b = bloco(api, pool.CLAUDE)
    assert len(b["accounts"]) == 3 and next(a for a in b["accounts"] if a["id"] == bia)["profiles"] == 4
    padrao = pool.folder_key(str((casa / ".claude").resolve()))
    assert api.post("/use", {"provider": pool.CLAUDE, "account": padrao})["ok"]
    assert next(a for a in bloco(api, pool.CLAUDE)["accounts"] if a["id"] == padrao)["profiles"] == 4


def test_troca_automatica_da_a_todos_os_perfis_todas_as_contas(api, claudes, motor):  # noqa: F811
    pool, _ = motor
    bia = next(a["id"] for a in bloco(api, pool.CLAUDE)["accounts"] if a["name"] == "bia")
    assert api.post("/use", {"provider": pool.CLAUDE, "account": bia, "auto": True})["ok"]
    assert bloco(api, pool.CLAUDE)["auto"] is True
    for p in ("alfa", "beta", "gama"):
        found = pool.rows(pool.CLAUDE, claudes / "profiles" / p)
        assert len(found) == 3 and not any(pool.rests_until(r) for r in found)


def test_login_que_so_um_perfil_tem_aparece_e_nao_e_oferecido(api, duas):  # noqa: F811
    gama = duas / "profiles/gama"
    d = le(gama / "auth.json")
    d["providers"], d["credential_pool"][CODEX] = {}, [
        {"id": "id-leo", "label": "leo", "auth_type": "oauth", "source": "manual:device_code", "priority": 0, **par("leo")}]
    (gama / "auth.json").write_text(json.dumps(d))
    leo = next(a for a in bloco(api, CODEX)["accounts"] if a["name"] == "leo")
    assert leo["only"] == "gama"
    assert api.post("/use", {"provider": CODEX, "account": leo["id"]})["error"]["key"] == "own_login"


def test_pasta_que_sumiu_nao_e_lida_nem_usada(api, claudes, casa, motor, leitura):  # noqa: F811
    pool, _ = motor
    bia = next(a["id"] for a in bloco(api, pool.CLAUDE)["accounts"] if a["name"] == "bia")
    shutil.rmtree(casa / "claude-bia")
    assert api.get(f"/limits?provider={pool.CLAUDE}&account={bia}")["windows"] == [] and leitura == []
    assert api.post("/use", {"provider": pool.CLAUDE, "account": bia})["error"]["key"] == "signed_out"


def test_limites_de_cada_conta_e_leitura_guardada(api, duas, leitura):  # noqa: F811
    r = api.get(f"/limits?provider={CODEX}&account=row:id-bia")
    assert r["windows"][0]["used"] == 42.0 and r["plan"] == "Pro"
    api.get(f"/limits?provider={CODEX}&account=row:id-bia")
    assert leitura == [(CODEX, par("bia")["access_token"])] or len(leitura) == 1
    assert api.get(f"/limits?provider={CODEX}&account=row:nada")["error"]["key"] == "account_gone"


def test_descanso_pela_rota(api, duas):  # noqa: F811
    corpo = {"provider": CODEX, "account": "row:id-bia"}
    assert api.post("/rest", {**corpo, "until": time.time() - 5})["error"]["key"] == "rest_past"
    assert api.post("/rest", {**corpo, "until": time.time() + 600})["ok"] and bloco(api, CODEX)["auto"] is False
    assert api.post("/rest", {**corpo, "until": None})["ok"] and bloco(api, CODEX)["auto"] is True
    assert api.post("/rest", {"provider": CODEX, "account": "row:id-ana", "until": time.time() + 600})["error"]["key"] == "rest_in_use"


def test_nome_da_conta(api, duas):  # noqa: F811
    corpo = {"provider": CODEX, "account": "row:id-bia"}
    assert api.post("/name", {**corpo, "name": "  Trabalho "})["ok"]
    assert "Trabalho" in [a["name"] for a in bloco(api, CODEX)["accounts"]]
    assert api.post("/name", {**corpo, "name": ""})["ok"] and "bia" in [a["name"] for a in bloco(api, CODEX)["accounts"]]


def test_troca_interrompida_e_desfeita_ao_abrir(api, duas, monkeypatch):  # noqa: F811
    pool, store = api.mod.pool, api.mod.store
    store.write_json(pool._journal(), {"provider": CODEX, "before": {"default": pool.snapshot(pool.rows(CODEX, duas))}})
    pool._put_first(CODEX, duas, "id-bia", True)
    assert api.get("/stuck")["ok"] and pool.pending() and escolhe(duas) == "bia"  # a aba da máquina só lê
    assert api.get("/state")["notice"] == {"key": "recovered"} and escolhe(duas) == "ana"
    assert api.get("/state")["notice"] is None


def test_um_bloco_quebrado_nao_esconde_os_outros(api, duas, monkeypatch):  # noqa: F811
    original = api.mod.pool.owners

    def quebra(prov):
        if prov == CODEX:
            raise RuntimeError("rt-segredo")
        return original(prov)
    monkeypatch.setattr(api.mod.pool, "owners", quebra)
    assert bloco(api, CODEX)["error"] == {"key": "unexpected", "cause": "RuntimeError"}
    assert bloco(api, api.mod.pool.CLAUDE)["error"] is None


FALSO_LOGIN = """
import sys
print("Signing in...\\n  1. Open this URL in your browser:\\n     \\033[94mhttps://auth.example/device\\033[0m\\n", flush=True)
print("  2. Enter this code:\\n     \\033[94mABCD-12345\\033[0m\\n", flush=True)
sys.stdin.read()
import time, pathlib, os
sinal = pathlib.Path(os.environ["HERMES_HOME"]) / "aprovado"
while not sinal.exists(): time.sleep(0.05)
sys.exit(int(sinal.read_text()))
"""


def espera(api, fase, s=10):
    fim = time.time() + s
    while time.time() < fim:
        r = api.get("/state")["sign_in"]
        if r["phase"] == fase:
            return r
        time.sleep(0.05)
    raise AssertionError(r)


@pytest.mark.parametrize("provider", [CODEX, "xai-oauth", "minimax-oauth"])
def test_login_hermes_isola_perfil(api, h, monkeypatch, provider):
    signin = api.mod.signin
    (h / "active_profile").write_text("beta\n")
    (h / "profiles/beta/.env").write_text("SWITCHBOARD_BETA=1\n")
    (h / ".env").write_text("SWITCHBOARD_ROOT=1\n")
    monkeypatch.setenv("HERMES_HOME", str(h / "profiles/beta"))
    assert signin.store.root() == h
    monkeypatch.setenv("https_proxy", "http://proxy.example:8080")
    monkeypatch.setenv("NODE_EXTRA_CA_CERTS", "fixture")
    for key in ("OPENAI_API_KEY", "TELEGRAM_BOT_TOKEN", "HERMES_PROFILE", "OTHER_SETTING", "LC_PRIVATE",
                "PYTHONPATH", "USER", "LOGNAME"):
        monkeypatch.setenv(key, "fixture")
    # A real child checks its own environment. Never copy the environment into a diagnostic.
    probe = """
import os, pathlib, sys
bad = {'OPENAI_API_KEY', 'TELEGRAM_BOT_TOKEN', 'HERMES_PROFILE', 'OTHER_SETTING', 'LC_PRIVATE'}
clean = not bad.intersection(os.environ) and 'fixture' not in os.environ.values()
assert os.environ.get('https_proxy') == 'http://proxy.example:8080'
root = pathlib.Path(sys.argv[1])
assert pathlib.Path(os.environ['HERMES_HOME']) == root and os.environ['PYTHONUNBUFFERED'] == '1'
# Load the real CLI startup with the plugin's arguments, without dispatching auth.
sys.argv = ['hermes', *sys.argv[2:]]
from hermes_cli.main import get_hermes_home
correct = get_hermes_home() == root and os.environ.get('SWITCHBOARD_ROOT') == '1' and 'SWITCHBOARD_BETA' not in os.environ
(root / 'clean').write_text(str(clean and correct))
"""
    line = signin.command(provider)
    assert line[:3] == [sys.executable, "-m", "hermes_cli.main"]
    monkeypatch.setattr(signin, "command", lambda p: [sys.executable, "-c", probe, str(h), *line[3:]])
    assert api.post("/sign-in", {"provider": provider})["ok"]
    assert espera(api, "error")["message"] == "sign_in_failed"  # no new account
    assert (h / "clean").read_text() == "True"


def test_login_mostra_pagina_e_codigo_e_a_conta_nova_entra_descansando(api, h, monkeypatch):
    monkeypatch.setattr(api.mod.signin, "command", lambda p: [sys.executable, "-c", FALSO_LOGIN])
    assert api.post("/sign-in", {"provider": CODEX})["ok"]
    r = espera(api, "waiting")
    fim = time.time() + 5
    while r["code"] is None and time.time() < fim:
        r = api.get("/state")["sign_in"]
    assert r["url"] == "https://auth.example/device" and r["code"] == "ABCD-12345"
    assert api.post("/sign-in", {"provider": CODEX})["error"]["key"] == "sign_in_open"
    poe(h, "bia", **par("bia"))
    (h / "aprovado").write_text("0")
    espera(api, "done")
    bia = next(a for a in bloco(api, CODEX)["accounts"] if a["name"] == "bia")
    assert bia["rests_until"] and not bia["in_use"] and escolhe(h) == "ana"


def test_login_recusado_e_cancelado(api, h, monkeypatch):
    monkeypatch.setattr(api.mod.signin, "command", lambda p: [sys.executable, "-c", FALSO_LOGIN])
    api.post("/sign-in", {"provider": CODEX})
    espera(api, "waiting")
    (h / "aprovado").write_text("1")
    assert espera(api, "error")["message"] == "sign_in_failed"
    (h / "aprovado").unlink()
    api.post("/sign-in", {"provider": CODEX})
    espera(api, "waiting")
    assert api.post("/sign-in/cancel", {})["sign_in"]["phase"] == "cancelled"
    assert api.post("/sign-in", {"provider": "anthropic"})["error"]["key"] == "no_sign_in_here"


def test_gasto_por_perfil(api, h):
    for nome, tok in (("", 10), ("profiles/beta", 500)):
        with sqlite3.connect(h / nome / "state.db") as c:
            c.execute("CREATE TABLE sessions (billing_provider, started_at, input_tokens, output_tokens, cache_read_tokens, "
                      "cache_write_tokens)")
            c.execute("INSERT INTO sessions VALUES (?,?,?,?,?,?)", (CODEX, time.time(), tok, 1, None, 2))
            c.execute("INSERT INTO sessions VALUES (?,?,?,?,?,?)", (CODEX, time.time() - 30 * 86400, 9999, 1, 0, 0))
    r = api.get(f"/spend?provider={CODEX}")["profiles"]
    assert [(x["profile"], x["tokens"]) for x in r] == [("beta", 503), ("default", 13)]


@pytest.fixture
def comando(duas, leitura, monkeypatch):  # noqa: F811
    import importlib.util
    spec = importlib.util.spec_from_file_location("tdc_comando", AQUI / "plugin/command.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_comando_mostra_e_troca(comando, duas):  # noqa: F811
    s = comando.run("")
    assert "1. Account 1 (in use)" in s and "2. ana (in use)" in s and "3. bia" in s  # 1: o Claude sem fila
    assert "⚠️" not in s
    assert "42% used" in s and "eyJ" not in s
    assert comando.run("use 9").startswith("There is no account 9")
    assert "bia is in use in" in comando.run("use 3") and escolhe(duas) == "bia"
    assert comando.run("use 3") == "bia is already in use."


def test_comando_em_portugues(comando, monkeypatch):
    import hermes_cli.config
    real = hermes_cli.config.load_config
    monkeypatch.setattr(hermes_cli.config, "load_config", lambda *a, **k: {**real(*a, **k), "display": {"language": "pt-br"}})
    assert "2. ana (em uso)" in comando.run("") and "Para trocar" in comando.run("")


def test_ler_o_estado_nao_toca_no_arquivo_de_logins(api, duas):  # noqa: F811
    d = le(duas / "auth.json")
    d["credential_pool"]["anthropic"] = [
        {"id": "s1", "label": "velha", "auth_type": "oauth", "source": "claude_code", "priority": 0, "access_token": "t1"},
        {"id": "m1", "label": "nova", "auth_type": "oauth", "source": "manual", "priority": 1, "access_token": "t2"}]
    (duas / "auth.json").write_text(json.dumps(d))
    antes = (duas / "auth.json").read_bytes()
    api.get("/state")
    assert (duas / "auth.json").read_bytes() == antes


def test_pasta_sem_ninguem_logado_e_recusada_e_mostrada(api, claudes, casa, motor):  # noqa: F811
    pool, _ = motor
    (casa / "claude-bia/.claude.json").unlink()
    bia = next(a["id"] for a in bloco(api, pool.CLAUDE)["accounts"] if a["name"] == "bia")
    assert api.get(f"/limits?provider={pool.CLAUDE}&account={bia}")["signed_out"] is True
    assert api.post("/use", {"provider": pool.CLAUDE, "account": bia})["error"]["key"] == "signed_out"


@pytest.mark.parametrize("saida, url, codigo", [
    ("  1. Open this URL in your browser:\n     \x1b[94mhttps://auth.example/codex/device\x1b[0m\n\n  2. Enter this code:\n"
     "     \x1b[94mABCD-12345\x1b[0m\n", "https://auth.example/codex/device", "ABCD-12345"),
    ("Starting Hermes login via MiniMax (global) OAuth...\nPortal: https://api.example\n  1. Open: https://api.example/ativar\n"
     "  2. If prompted, enter code: WXYZ99\nWaiting for approval...\n", "https://api.example/ativar", "WXYZ99"),
    ("Docs: https://docs.example\nOpen https://a.example/x\nATENCAO\nABCD-EFGH\nhttps://depois.example\n",
     "https://a.example/x", "ABCD-EFGH"),
])
def test_le_a_pagina_e_o_codigo_de_cada_login(api, saida, url, codigo):
    s = {"url": None, "code": None, "phase": "opening"}
    api.mod.signin._read(s, saida.splitlines())
    assert (s["url"], s["code"], s["phase"]) == (url, codigo, "waiting")


def test_nome_de_uma_linha_e_so_de_conta_que_existe(api, duas):  # noqa: F811
    assert api.post("/name", {"provider": "../../x", "account": "y", "name": "z"})["error"]["key"] == "account_gone"
    assert api.post("/name", {"provider": CODEX, "account": "row:id-bia", "name": "Bia\n**Falsa**"})["ok"]
    assert "Bia **Falsa**" in [a["name"] for a in bloco(api, CODEX)["accounts"]]


def test_comando_responde_em_palavras_quando_falha(comando, duas, monkeypatch):  # noqa: F811
    store = comando._engine()[0]

    def sem_disco(*a):
        raise OSError("rt-segredo")
    monkeypatch.setattr(store, "write_json", sem_disco)
    assert comando.run("use 3") == "Nothing changed (OSError)." and escolhe(duas) == "ana"


# --- alerta de perfil sem limite -------------------------------------------------

@pytest.fixture
def usos(monkeypatch):
    """usos["ana"] = [(rótulo, usado, escopo)]: a leitura de cada pasta Claude ou login OpenAI, pelo fim da credencial."""
    import agent.account_usage as au
    dados = {}

    def falsa(provider, api_key=None, **k):
        achado = next((v for quem, v in dados.items() if quem in str(api_key)), None)
        if achado is None:
            raise OSError("sem leitura")
        return SimpleNamespace(plan="", unavailable_reason=None, windows=tuple(
            SimpleNamespace(label=r, used_percent=u, detail=None, scope=e, reset_at=datetime(2027, 1, 1, tzinfo=UTC))
            for r, u, e in achado))
    monkeypatch.setattr(au, "fetch_account_usage", falsa)
    return dados


def modelo(home, provedor, nome):
    (home / "config.yaml").write_text(f"model:\n  provider: {provedor}\n  default: {nome}\n")


def semana(usado):
    return [("Current week", usado, "account")]


def test_uma_conta_claude_sem_fila_aparece_e_quem_nao_usa_claude_nao_ve(api, casa, h, motor):  # noqa: F811
    """O estado de quem tem um login só, e o que a troca da 1.x deixa: fila vazia e a pasta na configuração."""
    pool, store = motor
    b = bloco(api, pool.CLAUDE)
    assert [(a["id"], a["in_use"], a["profiles"], len(a["used_by"])) for a in b["accounts"]] == [
        (pool.folder_key(str((casa / ".claude").resolve())), True, 4, 4)]
    pasta = casa / "outra"
    pasta.mkdir()
    for _, home in store.profiles():
        (home / "config.yaml").write_text(json.dumps({
            "model": {"provider": pool.CLAUDE, "default": "claude-opus"},
            "plugins": {"entries": {pool.CLAUDE: {"settings": {"claude_config_dir": str(pasta)}}}}}))
    b = bloco(api, pool.CLAUDE)
    assert {a["id"]: a["profiles"] for a in b["accounts"]} == {
        pool.folder_key(str(pasta.resolve())): 4, pool.folder_key(str((casa / ".claude").resolve())): 0}
    assert not b["auto"] and not (casa / "hermes/auth.json").read_text().count("claude-config-dir")
    for _, home in store.profiles():
        modelo(home, CODEX, "gpt")
    assert bloco(api, pool.CLAUDE)["accounts"] == []


def test_alerta_diz_quem_esta_sem_limite_e_para_onde_ir(api, duas, usos, motor):  # noqa: F811
    _, store = motor
    for nome, home in store.profiles():
        modelo(home, "codex" if nome != "beta" else "outro", "gpt-5")
    contas = {r["id"]: r["access_token"] for r in le(duas / "auth.json")["credential_pool"][CODEX]}
    usos[contas["id-ana"]], usos[contas["id-bia"]] = semana(100), semana(20)
    s = api.get("/stuck")["stuck"]
    assert [(x["provider"], x["account"], x["go"]) for x in s] == [(CODEX, "row:id-ana", "row:id-bia")]
    assert s[0]["profiles"] == ["default", "alfa", "gama"]  # beta responde por outro provedor
    assert s[0]["back"] == datetime(2027, 1, 1, tzinfo=UTC).timestamp()
    assert api.post("/use", {"provider": CODEX, "account": "row:id-bia"})["ok"]
    assert api.get("/stuck")["stuck"] == []


@pytest.mark.parametrize("ana,bia,quantos,saida", [
    (semana(99.9), semana(0), 0, None),
    (semana(100), semana(100), 1, None),
    (semana(100), None, 1, None),  # sem leitura da outra, não se promete que ela tem limite
    (None, semana(0), 0, None),
    ([("Fable week", 100, "model")], semana(0), 0, None),  # nenhum perfil pede Fable
])
def test_alerta_so_com_prova(api, duas, usos, motor, ana, bia, quantos, saida):  # noqa: F811
    _, store = motor
    for _, home in store.profiles():
        modelo(home, CODEX, "gpt-5")
    contas = {r["id"]: r["access_token"] for r in le(duas / "auth.json")["credential_pool"][CODEX]}
    usos.update({contas[k]: v for k, v in (("id-ana", ana), ("id-bia", bia)) if v})
    s = api.get("/stuck")["stuck"]
    assert len(s) == quantos and all(x["go"] == saida for x in s)


def test_alerta_por_modelo_so_para_quem_pede_o_modelo(api, duas, usos, motor):  # noqa: F811
    _, store = motor
    for nome, home in store.profiles():
        modelo(home, CODEX, "claude-fable-5" if nome == "alfa" else "gpt-5")
    contas = {r["id"]: r["access_token"] for r in le(duas / "auth.json")["credential_pool"][CODEX]}
    usos[contas["id-ana"]] = [*semana(10), ("Fable week", 100, "model")]
    usos[contas["id-bia"]] = [*semana(30), ("Fable week", 100, "model")]
    s = api.get("/stuck")["stuck"]
    assert [(x["profiles"], x["go"]) for x in s] == [(["alfa"], None)]


def test_comando_abre_com_o_alerta(comando, usos, duas, motor):  # noqa: F811
    _, store = motor
    for _, home in store.profiles():
        modelo(home, CODEX, "gpt-5")
    contas = {r["id"]: r["access_token"] for r in le(duas / "auth.json")["credential_pool"][CODEX]}
    usos[contas["id-ana"]], usos[contas["id-bia"]] = semana(100), semana(20)
    comando._engine()[2]._kept.clear()
    primeira, segunda = comando.run("").splitlines()[:2]
    assert primeira.startswith("⚠️ ") and "default, alfa, beta, gama" in primeira and "/accounts use 2" in segunda
    usos[contas["id-ana"]] = semana(5)
    comando._engine()[2]._kept.clear()
    assert "⚠️" not in comando.run("")


# --- vindo da 1.x, e de outra máquina ----------------------------------------------

def test_depois_da_troca_da_1x_as_duas_contas_continuam_e_da_para_ir_e_voltar(api, casa, h, motor):  # noqa: F811
    """A 1.x grava a pasta na configuração de cada perfil e esvazia a fila: é o que fica depois de uma troca da 1.x."""
    pool, store = motor
    pasta = casa / "conta-p"
    pasta.mkdir()
    (pasta / ".claude.json").write_text(json.dumps({"oauthAccount": {"accountUuid": "p", "emailAddress": "p@falso.test"}}))
    for _, home in store.profiles():
        (home / "config.yaml").write_text(json.dumps({
            "model": {"provider": pool.CLAUDE, "default": "claude-opus"},
            "plugins": {"entries": {pool.CLAUDE: {"settings": {"claude_config_dir": str(pasta)}}}}}))
        d = le(home / "auth.json") if (home / "auth.json").exists() else {"version": 1, "providers": {}, "credential_pool": {}}
        d["credential_pool"][pool.CLAUDE] = []
        (home / "auth.json").write_text(json.dumps(d))
    nova, padrao = (pool.folder_key(str(p.resolve())) for p in (pasta, casa / ".claude"))
    assert {a["id"]: a["profiles"] for a in bloco(api, pool.CLAUDE)["accounts"]} == {nova: 4, padrao: 0}
    for chave in (padrao, nova, padrao):
        assert api.post("/use", {"provider": pool.CLAUDE, "account": chave})["changed"] == 4
        assert {a["id"]: a["profiles"] for a in bloco(api, pool.CLAUDE)["accounts"]}[chave] == 4
        for _, home in store.profiles():  # a pasta que o provedor real entrega ao Claude Code
            assert escolhe(home, pool.CLAUDE) == {nova: "conta-p", padrao: ".claude"}[chave]


def test_as_mesmas_rotas_pela_porta_de_outra_maquina(api, duas, leitura):  # noqa: F811
    import importlib.util
    spec = importlib.util.spec_from_file_location("tdc_inicio", AQUI / "plugin/__init__.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    portas = {}
    m.register(SimpleNamespace(register_rpc=portas.__setitem__, register_command=lambda *a, **k: None,
                               register_middleware=lambda *a: None, register_hook=lambda *a: None, on_unload=lambda f: f()))

    def pede(path, body=None):
        r = portas["call"]({"path": path, "body": body}, session_id=None)
        api.sem_token(json.dumps(r, allow_nan=False))
        return r
    assert pede("/state")["providers"] == api.get("/state")["providers"]
    assert pede(f"/limits?provider={CODEX}&account=row%3Aid-ana")["windows"][0]["used"] == 42
    assert pede("/stuck") == {**api.get("/stuck"), "stuck": []} and pede(f"/spend?provider={CODEX}")["ok"]
    assert pede("/use", {"provider": CODEX, "account": "row:id-bia", "auto": False})["ok"] and escolhe(duas) == "bia"
    assert pede("/name", {"provider": CODEX, "account": "row:id-bia", "name": "Trabalho"})["ok"]
    assert pede("/rest", {"provider": CODEX, "account": "row:id-bia", "until": time.time() + 60})["error"]["key"] == "rest_in_use"
    assert pede("/nada")["error"]["key"] == "no_plugin"
    for ruim in (("/use", {}), ("/use", None), ("/limits", None), ("/use", {"provider": 1, "account": []})):
        assert pede(*ruim)["error"]["key"] == "unexpected"


def test_estado_diz_o_nome_da_maquina_e_quantos_perfis(api, monkeypatch):
    r = api.get("/stuck")["machine"]
    assert r["name"] and "\n" not in r["name"] and r["profiles"] >= 1
    loja = api.mod.store
    ler = loja.machine.__wrapped__
    monkeypatch.setattr(loja.socket, "gethostname", lambda: "casa.rede.local")
    monkeypatch.setattr(loja.sys, "platform", "linux")
    assert ler() == "casa"
    monkeypatch.setattr(loja.sys, "platform", "darwin")
    monkeypatch.setattr(loja.subprocess, "run", lambda *a, **k: (_ for _ in ()).throw(OSError()))
    assert ler() == "casa"


# --- 2.2: a mesma conta em várias máquinas, e o login do Claude pelo pop-up ------------

def claude_do_pop_up(api, codigo, conta=""):
    """Abre o login, espera a página e devolve o código. A fase em que parou."""
    from hermes_switchboard_engine import pool
    r = api.post("/sign-in", {"provider": pool.CLAUDE, "account": conta})
    assert r["ok"], r
    assert espera(api, "waiting")["url"] == "https://claude.example/oauth?code=true"
    r = api.post("/sign-in/code", {"code": codigo})
    assert r["ok"] and codigo not in json.dumps(r)
    fim = time.time() + 15
    while (r := api.get("/state")["sign_in"])["phase"] == "checking" and time.time() < fim:
        time.sleep(0.05)
    return r


def pastas_novas(h):
    return sorted((h / "cli-logins").glob("*/account-*"))


def test_login_do_claude_pelo_pop_up_entra_sem_virar_a_conta_em_uso(api, casa, h, motor, monkeypatch):  # noqa: F811
    monkeypatch.setenv("USER", "fixture")
    monkeypatch.setenv("LOGNAME", "fixture")
    monkeypatch.setenv("CLAUDE_CODE_OAUTH_TOKEN", "fixture")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "fixture")
    pool, store = motor
    antes = {n: ((home / "config.yaml").read_text(), le(home / "auth.json") if (home / "auth.json").exists() else None)
             for n, home in store.profiles()}
    em_uso = next(a["id"] for a in bloco(api, pool.CLAUDE)["accounts"] if a["in_use"])
    assert bloco(api, pool.CLAUDE)["join"] == "page"
    r = claude_do_pop_up(api, "ok-bia")
    assert r["phase"] == "done" and len(pastas_novas(h)) == 1
    b = bloco(api, pool.CLAUDE)
    nova = next(a for a in b["accounts"] if a["id"] == r["account"])
    assert nova["name"] == "bia@falso.test" and nova["signed_in"] and not nova["in_use"] and nova["only"] is None
    assert next(a["id"] for a in b["accounts"] if a["in_use"]) == em_uso and not b["auto"]
    assert antes == {n: ((home / "config.yaml").read_text(), le(home / "auth.json") if (home / "auth.json").exists() else None)
                     for n, home in store.profiles()}  # nenhum perfil mudou
    assert (casa / "navegador").read_text().endswith("/true")  # nada abre na tela da outra máquina
    assert api.post("/use", {"provider": pool.CLAUDE, "account": nova["id"]})["changed"] == 4
    assert next(a for a in bloco(api, pool.CLAUDE)["accounts"] if a["id"] == nova["id"])["profiles"] == 4


@pytest.mark.parametrize("codigo,motivo", [("errado", "code_refused"), ("ok-ana", "already_here")])
def test_login_do_claude_que_nao_vale_nao_deixa_rastro(api, h, motor, codigo, motivo):  # noqa: F811
    pool, _ = motor
    antes = bloco(api, pool.CLAUDE)["accounts"]
    r = claude_do_pop_up(api, codigo)
    assert (r["phase"], r["message"]) == ("error", motivo)
    fim = time.time() + 5
    while pastas_novas(h) and time.time() < fim:
        time.sleep(0.05)
    assert pastas_novas(h) == [] and bloco(api, pool.CLAUDE)["accounts"] == antes


def test_login_do_claude_cancelado_e_codigos_fora_de_hora(api, h, motor):  # noqa: F811
    pool, _ = motor
    assert api.post("/sign-in/code", {"code": "ok-bia"})["error"]["key"] == "sign_in_closed"
    api.post("/sign-in", {"provider": pool.CLAUDE})
    espera(api, "waiting")
    for ruim in ("", "  ", "a\nb", "x" * 4001):
        assert api.post("/sign-in/code", {"code": ruim})["error"]["key"] == "bad_code"
    assert api.post("/sign-in", {"provider": CODEX})["error"]["key"] == "sign_in_open"
    assert api.post("/sign-in/cancel", {})["sign_in"]["phase"] == "cancelled"
    fim = time.time() + 8
    while pastas_novas(h) and time.time() < fim:
        time.sleep(0.05)
    assert pastas_novas(h) == [] and api.post("/sign-in/code", {"code": "ok-bia"})["error"]["key"] == "sign_in_closed"
    assert api.post("/sign-in", {"provider": pool.CLAUDE, "account": "dir:nada"})["error"]["key"] == "account_gone"


def test_entrar_de_novo_usa_a_mesma_pasta_e_corrige_o_nome(api, casa, h, motor):  # noqa: F811
    pool, _ = motor
    (casa / ".claude.json").unlink()
    padrao = pool.folder_key(str((casa / ".claude").resolve()))
    api.post("/name", {"provider": pool.CLAUDE, "account": padrao, "name": "velha@falso.test"})
    a = next(b for b in api.get("/look")["providers"] if b["id"] == pool.CLAUDE)["accounts"][0]
    assert not a["signed_in"] and a["who"]  # deslogada, e ainda se sabe de quem era
    assert claude_do_pop_up(api, "ok-ana", padrao)["account"] == padrao and pastas_novas(h) == []
    b = next(b for b in api.get("/look")["providers"] if b["id"] == pool.CLAUDE)["accounts"]
    assert [(x["id"], x["name"], x["signed_in"], x["in_use"]) for x in b] == [(padrao, "ana@falso.test", True, True)]


def test_login_espera_a_troca_em_andamento_e_sobrevive_a_uma_desfeita(api, h, motor, monkeypatch):  # noqa: F811
    """A troca interrompida devolve a lista de contas de antes dela: a conta que entrou no meio não pode sumir."""
    pool, store = api.mod.pool, api.mod.store
    padrao = next(a["id"] for a in bloco(api, pool.CLAUDE)["accounts"])
    api.post("/sign-in", {"provider": pool.CLAUDE})
    espera(api, "waiting")
    with store.lock():
        antes = {"default": {**pool.snapshot([]), "set": "/nada", "was": None, "rows": []}}
        for p in (pool._journal_copy(), pool._journal()):
            store.write_json(p, {"provider": pool.CLAUDE, "before": antes, "known": {}})
        monkeypatch.setattr(pool, "_restore", lambda *a: (_ for _ in ()).throw(OSError()))
        api.http.post("/api/plugins/hermes-switchboard/sign-in/code", json={"code": "ok-bia"})
        time.sleep(1.5)
        assert api.mod.signin.status()["phase"] == "checking"
    fim = time.time() + 10
    while api.mod.signin.status()["phase"] == "checking" and time.time() < fim:
        time.sleep(0.05)
    nova = api.mod.signin.status()["account"]
    assert nova and pool.pending()  # a troca velha ainda não pôde ser desfeita
    monkeypatch.undo()
    monkeypatch.setenv("HOME", str(h.parent))
    monkeypatch.setenv("HERMES_HOME", str(h))
    with store.lock():
        assert pool.recover() == "recovered"
    assert {a["id"] for a in pool_contas(api, pool)} == {padrao, nova}


def pool_contas(api, pool):
    return next(b for b in api.mod.accounts.state() if b["id"] == pool.CLAUDE)["accounts"]


def test_a_mesma_conta_tem_a_mesma_marca_e_o_olhar_nao_muda_nada(api, duas, casa, monkeypatch):  # noqa: F811
    import agent.account_usage as au

    fila = {r["id"]: r["access_token"] for r in le(duas / "auth.json")["credential_pool"][CODEX]}
    monkeypatch.setattr(au, "fetch_account_usage", lambda provider, api_key=None, **k: SimpleNamespace(
        **vars(foto()), identity="codex:org-ana:user-ana" if api_key == fila["id-ana"] else None))
    pool, store = api.mod.pool, api.mod.store
    store.write_json(pool._journal(), {"provider": CODEX, "before": {"default": pool.snapshot(pool.rows(CODEX, duas))}})
    pool._put_first(CODEX, duas, "id-bia", True)
    r = api.get("/look")
    assert r["pending"] is True and pool.pending() and escolhe(duas) == "bia"  # quem desfaz é /state
    contas = {(b["id"], a["name"]): a for b in r["providers"] for a in b["accounts"]}
    marca = api.mod.who.mark
    assert contas[CODEX, "ana"]["who"] == marca("codex:org-ana:user-ana") and contas[CODEX, "bia"]["who"] == ""
    assert contas[pool.CLAUDE, "ana@falso.test"]["who"] == marca("ANA@falso.test ")
    assert "org-ana" not in json.dumps(r) and r["machine"]["profiles"] == 4


def test_marca_pela_pasta_nao_confunde_duas_maquinas(api, casa, monkeypatch):
    """~/.claude tem o mesmo id em todo Mac e guarda contas diferentes: só a marca separa."""
    def claude():
        api.mod.who._said.clear()
        return next(b for b in api.get("/look")["providers"] if b["id"] == api.mod.pool.CLAUDE)["accounts"][0]
    aqui = claude()
    (casa / ".claude.json").write_text(json.dumps({"oauthAccount": {"accountUuid": "z", "emailAddress": "z@falso.test"}}))
    la = claude()
    assert aqui["id"] == la["id"] and aqui["who"] and la["who"] and aqui["who"] != la["who"]
    (casa / ".local/bin/claude").write_text("#!/bin/sh\nexit 3\n")
    mudo = claude()  # o Claude Code não respondeu: a conta segue na lista, como antes
    assert mudo["signed_in"] and mudo["who"] == la["who"]


def do_claude(api):
    return next(b for b in api.get("/look")["providers"] if b["id"] == api.mod.pool.CLAUDE)["accounts"]


def test_entrar_de_novo_com_outra_pessoa_e_recusado_e_desfeito(api, casa, h, motor):  # noqa: F811
    """Os perfis já usam a pasta: o login de outra pessoa ali trocaria a conta de todos sem ninguém pedir."""
    padrao = do_claude(api)[0]
    (casa / ".claude.json").unlink()
    api.mod.who._said.clear()
    for _ in range(2):  # a recusa não faz a segunda tentativa aceitar a outra pessoa
        r = claude_do_pop_up(api, "ok-bia", padrao["id"])
        assert (r["phase"], r["message"]) == ("error", "other_account")
        assert not (casa / ".claude.json").exists()  # saiu pelo comando do próprio Claude Code
        a = do_claude(api)[0]
        assert not a["signed_in"] and a["who"] == padrao["who"]
    r = claude_do_pop_up(api, "ok-ana", padrao["id"])
    assert (r["phase"], r["again"], r["name"]) == ("done", True, "ana@falso.test")
    a = do_claude(api)[0]
    assert a["signed_in"] and a["who"] == padrao["who"] and a["profiles"] == padrao["profiles"]
    r = api.post("/sign-in", {"provider": api.mod.pool.CLAUDE, "account": padrao["id"]})
    fim = time.time() + 10
    while (r := api.get("/state")["sign_in"])["phase"] == "opening" and time.time() < fim:
        time.sleep(0.05)
    assert r["message"] == "still_in" and (casa / ".claude.json").exists()  # um login bom não é posto em risco


def test_outra_pessoa_nao_fica_na_pasta_nem_quando_o_login_e_cancelado(api, casa, h, monkeypatch):
    padrao = do_claude(api)[0]
    (casa / ".claude.json").unlink()
    signin, de_verdade = api.mod.signin, api.mod.signin._wait

    def cancela_tarde(s, *a, **k):
        fim = de_verdade(s, *a, **k)
        s.update(cancelled=True, phase="cancelled")
        return fim
    monkeypatch.setattr(signin, "_wait", cancela_tarde)
    assert claude_do_pop_up(api, "ok-bia", padrao["id"])["phase"] == "cancelled"
    fim = time.time() + 10
    while not (casa / "logouts").exists() and time.time() < fim:
        time.sleep(0.05)
    assert not (casa / ".claude.json").exists()


def test_login_que_o_provedor_recusa_volta_a_oferecer_entrar(api, casa, h, monkeypatch):
    """O arquivo diz que está logado, e o provedor já não aceita: sem isto não havia como entrar de novo."""
    pool, limits = api.mod.pool, api.mod.limits
    conta = do_claude(api)[0]
    recusa = {"windows": [], "plan": "", "reason": "please log in", "signed_out": True}
    de_verdade = limits._ask
    monkeypatch.setattr(limits, "_ask", lambda *a: recusa)
    limits._kept.clear()
    limits.read(pool.CLAUDE, conta["id"])
    a = do_claude(api)[0]
    assert not a["signed_in"] and a["who"] == conta["who"]
    r = claude_do_pop_up(api, "ok-ana", conta["id"])
    assert r["phase"] == "done"
    monkeypatch.setattr(limits, "_ask", de_verdade)
    assert do_claude(api)[0]["signed_in"]


@pytest.mark.parametrize("resposta,motivo", [("boa", "still_in"), ("falha", "sign_in_failed")])
def test_leitura_velha_nao_poe_um_login_bom_em_risco(api, casa, h, monkeypatch, resposta, motivo):
    """A leitura guardada diz que caiu, e a pessoa já entrou de novo pelo terminal: pergunta outra vez antes de mexer."""
    pool, limits, signin = api.mod.pool, api.mod.limits, api.mod.signin
    conta = do_claude(api)[0]
    limits._kept[pool.CLAUDE, conta["id"]] = (time.monotonic(), {"windows": [], "plan": "", "reason": "log in", "signed_out": True})
    if resposta == "falha":
        monkeypatch.setattr(limits, "_ask", lambda *a: (_ for _ in ()).throw(OSError()))
    antes = (casa / ".claude.json").read_text()
    api.post("/sign-in", {"provider": pool.CLAUDE, "account": conta["id"]})
    fim = time.time() + 10
    while signin.status()["phase"] == "opening" and time.time() < fim:
        time.sleep(0.05)
    assert (signin.status()["phase"], signin.status()["message"]) == ("error", motivo)
    assert signin._now["proc"] is None and not (casa / "logouts").exists() and (casa / ".claude.json").read_text() == antes


def test_claude_que_nao_responde_depois_do_login_nao_vira_falta_de_assinatura(api, casa, h, monkeypatch):
    padrao = do_claude(api)[0]
    (casa / ".claude.json").unlink()
    who, signin = api.mod.who, api.mod.signin
    pergunta, espera_o_fim = who.claude, signin._wait

    def depois(*a, **k):
        fim = espera_o_fim(*a, **k)
        monkeypatch.setattr(who, "claude", lambda *a, **k: None)
        return fim
    monkeypatch.setattr(signin, "_wait", depois)
    r = claude_do_pop_up(api, "ok-ana", padrao["id"])
    assert (r["phase"], r["message"]) == ("error", "not_sure")
    assert (casa / ".claude.json").exists() and not (casa / "logouts").exists()  # o login terminou bem: não se perde
    monkeypatch.setattr(who, "claude", pergunta)
    assert do_claude(api)[0]["who"] == padrao["who"]


def test_chaves_trancadas_nao_viram_conta_deslogada_nem_abrem_login(api, casa, h, monkeypatch):
    """Num Mac aberto à distância o login existe e o Claude não o alcança: dizer "deslogada" faria a pessoa entrar à toa."""
    pool, limits, who = api.mod.pool, api.mod.limits, api.mod.who
    conta = do_claude(api)[0]
    assert conta["signed_in"] and not conta["locked"]
    (casa / ".claude.json").unlink()
    who._said.clear()
    monkeypatch.setattr(who, "locked", lambda: False)
    assert not do_claude(api)[0]["signed_in"] and not do_claude(api)[0]["locked"]
    who._said.clear()
    monkeypatch.setattr(who, "locked", lambda: True)
    a = do_claude(api)[0]
    assert a["locked"] and not a["signed_in"] and a["who"] == conta["who"]
    for qual in ("", conta["id"]):
        r = api.post("/sign-in", {"provider": pool.CLAUDE, "account": qual})
        assert not r["ok"] and r["error"]["key"] == "keychain_locked"
    assert not (casa / "navegador").exists() and pastas_novas(h) == []
    leitura = {"windows": [], "plan": "", "reason": "", "signed_out": True, "locked": True}
    limits._kept[pool.CLAUDE, conta["id"]] = (time.monotonic(), leitura)
    with pytest.raises(api.mod.store.Refused, match="keychain_locked"):
        limits.refuse_signed_out(pool.CLAUDE, conta["id"])


def test_chaves_abertas_a_leitura_de_antes_nao_vale_mais(api, casa, h, monkeypatch):
    """Sem isto, a conta logada seguia "trancada" ou "deslogada" por minutos, e a troca era recusada."""
    pool, limits, who = api.mod.pool, api.mod.limits, api.mod.who
    login = (casa / ".claude.json").read_text()
    (casa / ".claude.json").unlink()
    monkeypatch.setattr(who, "locked", lambda: True)
    fora = {"windows": [], "plan": "", "reason": "", "signed_out": True, "locked": True}
    monkeypatch.setattr(limits, "_ask", lambda *a: fora)
    conta = do_claude(api)[0]
    assert limits.read(pool.CLAUDE, conta["id"])["locked"] and conta["locked"]
    perguntas = []
    monkeypatch.setattr(limits, "_ask", lambda p, k: perguntas.append(p) or {**fora, "signed_out": False, "locked": False})
    assert limits.read(pool.CLAUDE, conta["id"])["locked"] and not perguntas  # ainda trancadas: a leitura guardada serve
    (casa / ".claude.json").write_text(login)
    monkeypatch.setattr(who, "locked", lambda: False)
    a = do_claude(api)[0]
    assert a["signed_in"] and not a["locked"]
    limits.refuse_signed_out(pool.CLAUDE, conta["id"])
    assert perguntas.count(pool.CLAUDE) == 1


def test_quem_entrou_pelo_terminal_deixa_de_aparecer_deslogado(api, casa, h, monkeypatch):
    """A leitura de "deslogada" vale 10 segundos, e não os 2 minutos das outras: a pessoa pode ter entrado por fora."""
    pool, limits = api.mod.pool, api.mod.limits
    conta = do_claude(api)[0]
    fora = {"windows": [], "plan": "", "reason": "", "signed_out": True}

    def velha(s):
        limits._kept[pool.CLAUDE, conta["id"]] = (time.monotonic() - s, fora)
    perguntas = []
    monkeypatch.setattr(limits, "_ask", lambda p, k: perguntas.append(p) or {**fora, "signed_out": False})
    velha(5)
    assert not do_claude(api)[0]["signed_in"] and pool.CLAUDE not in perguntas  # recém-lida: não insiste com o provedor
    velha(11)
    assert do_claude(api)[0]["signed_in"] and perguntas.count(pool.CLAUDE) == 1
    velha(11)
    limits.refuse_signed_out(pool.CLAUDE, conta["id"])
    assert perguntas.count(pool.CLAUDE) == 2


@pytest.mark.parametrize("sistema,codigo,diz", [
    ("darwin", 36, True), ("darwin", 0, False), ("darwin", 50, False), ("linux", 36, False)])
def test_so_o_cadeado_das_chaves_e_perguntado(api, monkeypatch, sistema, codigo, diz):
    who, pedidos = api.mod.who, []
    monkeypatch.setattr(who.sys, "platform", sistema)
    monkeypatch.setattr(who.subprocess, "run", lambda cmd, **k: pedidos.append(cmd[1]) or type("R", (), {"returncode": codigo}))
    assert who.locked() is diz and pedidos == (["show-keychain-info"] if sistema == "darwin" else [])


def test_nenhum_outro_programa_recebe_chave_de_outro_servico(api, casa, monkeypatch):
    who, store, vistos = api.mod.who, api.mod.store, []
    chaves = ("OPENAI_API_KEY", "TELEGRAM_BOT_TOKEN", "AWS_SECRET_ACCESS_KEY", "CLAUDE_CODE_OAUTH_TOKEN", "HERMES_HOME")
    for k in chaves:
        monkeypatch.setenv(k, "segredo")
    for k in ("https_proxy", "NODE_EXTRA_CA_CERTS", "LC_ALL", "USER", "LOGNAME"):
        monkeypatch.setenv(k, "passa")
    real = who.subprocess.run
    monkeypatch.setattr(who.subprocess, "run", lambda cmd, **k: vistos.append((cmd[-1], k.get("env"))) or real(cmd, **k))
    monkeypatch.setattr(who.sys, "platform", "darwin")
    who.locked()
    monkeypatch.setattr(who, "cli", lambda: str(casa / ".local/bin/claude"))
    folder = str(casa / ".claude")
    assert who.claude(folder, now=True)["in"]
    assert who.sign_out(folder) and (casa / "logouts").exists()
    store.machine.cache_clear()
    store.machine()
    assert {quem for quem, _ in vistos} >= {"status", "logout", "ComputerName", str(casa / "Library/Keychains/login.keychain-db")}
    for quem, env in vistos:
        assert env is not None and not set(chaves) & set(env), quem
        if quem in ("status", "logout"):
            assert env["PATH"] and env["HOME"] and env["LC_ALL"] == "passa"
            assert not {"https_proxy", "NODE_EXTRA_CA_CERTS"}.intersection(env)
        else:
            assert env == {}


def test_pasta_de_login_interrompido_por_reinicio_sai_no_proximo_login(api, casa, h):
    signin = api.mod.signin
    api.post("/sign-in", {"provider": api.mod.pool.CLAUDE})
    espera(api, "waiting")
    velha, = pastas_novas(h)
    proc = signin._now["proc"]
    signin._now = None  # o que o reinício faz com a memória
    assert signin.store.read_json(signin._open_file(), {})["folder"] == str(velha)
    signin._sweep()
    assert velha.exists()  # o programa ainda está aberto: não se mexe na pasta dele
    antiga = signin.shutil.rmtree
    signin.shutil.rmtree = lambda *a, **k: None  # no reinício, o "finally" do login também não roda
    try:
        proc.kill()
        proc.wait()
        fim = time.time() + 10
        while signin._open_file().exists() and time.time() < fim:
            time.sleep(0.05)
    finally:
        signin.shutil.rmtree = antiga
    assert velha.exists()
    (velha / ".claude.json").write_text(json.dumps({"oauthAccount": {"accountUuid": "b", "emailAddress": "bia@falso.test"}}))
    signin.store.write_json(signin._open_file(), {"folder": str(velha), "host": proc.pid, "child": proc.pid})
    fora = casa / "fora"
    fora.mkdir()
    assert claude_do_pop_up(api, "ok-bia")["phase"] == "done"
    assert not velha.exists() and str(velha) in (casa / "logouts").read_text() and len(pastas_novas(h)) == 1
    signin.store.write_json(signin._open_file(), {"folder": str(fora), "host": proc.pid, "child": proc.pid})
    signin._sweep()
    signin.store.write_json(signin._open_file(), {"folder": str(pastas_novas(h)[0]), "host": proc.pid, "child": proc.pid})
    signin._sweep()
    assert fora.exists() and len(pastas_novas(h)) == 1  # nada fora do lugar do plugin, nem uma conta da lista


def test_conta_repetida_sai_antes_de_a_pasta_ser_apagada(api, casa, h, motor):  # noqa: F811
    assert claude_do_pop_up(api, "ok-ana")["message"] == "already_here"
    fim = time.time() + 10
    while pastas_novas(h) and time.time() < fim:
        time.sleep(0.05)
    assert pastas_novas(h) == [] and "account-" in (casa / "logouts").read_text()  # parte do login mora nas Chaves do Mac
    assert (casa / ".claude.json").exists()
