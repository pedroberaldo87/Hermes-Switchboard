"""Correções da revisão antes da primeira versão pública. Cada teste é um defeito que ela apontou."""
import importlib.util
import json
import sys
import threading
import time
from types import SimpleNamespace

import pytest
from conftest import AQUI, le
from test_api import CODEX, comando, leitura  # noqa: F401
from test_auto import quatro  # noqa: F401
from test_pool import claudes, motor  # noqa: F401
from test_prova_descanso import duas, escolhe, poe, sem_rede  # noqa: F401


def test_o_codigo_nao_le_env_nem_usa_nome_generico():
    codigo = {p.name: p.read_text() for p in (AQUI / "plugin").rglob("*.py")}
    for nome, texto in codigo.items():
        assert "load_env" not in texto and "auth_external_process" not in texto and "sys.path" not in texto, nome


def test_token_do_perfil_continua_sendo_visto(claudes, motor):  # noqa: F811
    pool, _ = motor
    beta = claudes / "profiles/beta"
    assert not pool._has_token(beta)
    (beta / ".env").write_text("CLAUDE_CODE_OAUTH_TOKEN=token-falso\n")
    assert pool._has_token(beta) and not pool._has_token(claudes / "profiles/alfa")


def test_arquivo_estragado_e_guardado_e_avisado(api, duas):  # noqa: F811
    store = api.mod.store
    assert api.get("/look")["damaged"] is False
    nomes = store.data_dir() / "names.json"
    nomes.write_text('{"meio": "cort')
    assert api.get("/look")["damaged"] is True
    assert nomes.read_text() == '{"meio": "cort'  # olhar não muda nada
    assert api.post("/name", {"provider": CODEX, "account": "row:id-ana", "name": "Casa"})["ok"]
    assert (store.data_dir() / "names.damaged").read_text() == '{"meio": "cort'
    assert "Casa" in nomes.read_text() and api.get("/look")["damaged"] is False


def test_arquivo_que_nao_se_deixa_ler_nao_e_regravado(api, duas, monkeypatch):  # noqa: F811
    store = api.mod.store
    nomes = store.data_dir() / "names.json"
    nomes.write_text('{"a": "b"}')
    nomes.chmod(0)
    try:
        assert not api.post("/name", {"provider": CODEX, "account": "row:id-ana", "name": "Casa"})["ok"]
    finally:
        nomes.chmod(0o600)
    assert le(nomes) == {"a": "b"}


def test_o_vigia_que_nao_trabalha_avisa_e_depois_retira_o_aviso(api, quatro, monkeypatch):  # noqa: F811
    auto = api.mod.auto
    quatro.liga()
    fim, vezes = threading.Event(), []
    monkeypatch.setattr(auto, "LOOK_S", 0.01)
    monkeypatch.setattr(auto, "TRY_AGAIN_S", 0)

    def quebra(provider):
        vezes.append(provider)
        if len(vezes) < 6:
            raise AttributeError("o Hermes mudou")
        return 0
    monkeypatch.setattr(auto, "step", quebra)
    guardou, vistos = auto._failing, []
    monkeypatch.setattr(auto, "_failing", lambda p, why: (guardou(p, why), vistos.append([x.get("failed") for x in auto.changes()])))
    f = threading.Thread(target=auto.watch, args=(fim,))
    f.start()
    ate = time.time() + 10
    while len(vezes) < 7 and time.time() < ate:
        time.sleep(0.02)
    fim.set()
    f.join(10)
    assert ["AttributeError"] in vistos  # dito na tela
    assert auto.changes() == [] and vezes.count(CODEX) >= 6  # voltou a funcionar: o aviso sai


def test_uma_falha_so_nao_vira_aviso(api, quatro):  # noqa: F811
    assert api.mod.auto.TELL_AFTER > 1


def test_vigia_que_nao_carrega_tenta_de_novo(monkeypatch):
    spec = importlib.util.spec_from_file_location("tdc_raiz", AQUI / "plugin/__init__.py")
    raiz = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(raiz)
    tentou, pronto = [], threading.Event()

    def parte(arquivo):
        tentou.append(arquivo)
        if len(tentou) == 1:
            raise ImportError("ainda não")
        return SimpleNamespace(auto=SimpleNamespace(watch=lambda stop: (pronto.set(), stop.wait(5))))
    monkeypatch.setattr(raiz, "_part", parte)

    class Rapido(threading.Event):
        def wait(self, s=None):
            return super().wait(0.01 if s == 60 else s)
    monkeypatch.setattr(raiz.threading, "Event", Rapido)
    sair = []
    raiz.register(SimpleNamespace(on_unload=sair.append, register_rpc=lambda *a: None, register_command=lambda *a, **k: None,
                                  register_middleware=lambda *a: None, register_hook=lambda *a: None))
    assert pronto.wait(5) and len(tentou) == 2
    sair[0]()


def test_numero_de_uma_lista_antiga_nao_troca(comando, duas):  # noqa: F811
    comando.run("")
    poe(duas, "aaa")
    texto = comando.run("use 3")
    assert "nothing was done" in texto and "aaa" in texto and escolhe(duas) == "ana"
    n = next(x.split(".")[0] for x in texto.splitlines() if ". bia" in x)
    assert "bia is in use" in comando.run(f"use {n}") and escolhe(duas) == "bia"


def test_troca_pelo_chat_respeita_a_troca_do_hermes(comando, duas):  # noqa: F811
    accounts = comando._engine()[3]
    comando.run("")
    assert accounts.block(CODEX)["auto"] is True
    comando.run("use 3")
    assert escolhe(duas) == "bia" and accounts.block(CODEX)["auto"] is True


def test_devolver_antes_de_desinstalar(comando, claudes):  # noqa: F811
    store, pool, _, accounts, _ = comando._engine()
    bia = next(a["id"] for a in accounts.block(pool.CLAUDE)["accounts"] if a["name"].startswith("bia"))
    antes = {pool.account_key(r) for r in pool.rows(pool.CLAUDE, claudes)}
    with store.lock():
        pool.switch(pool.CLAUDE, bia)
    assert "claude_config_dir" in (claudes / "config.yaml").read_text() and not pool.rows(pool.CLAUDE, claudes)
    assert "Claude" in comando.run("release")
    assert {pool.account_key(r) for r in pool.rows(pool.CLAUDE, claudes)} >= antes
    b = accounts.block(pool.CLAUDE)
    assert b["auto"] is True and accounts.current(b)["id"] == bia and not any(a["rests_until"] for a in b["accounts"])


def test_provedor_inventado_nao_e_perguntado(api, leitura):  # noqa: F811
    api.get("/limits?provider=inventado&account=own")
    assert leitura == []


def test_sem_o_plugin_do_claude_nao_ha_cartao_dele_vazio(api, duas, monkeypatch):  # noqa: F811
    import providers
    real = providers.get_provider_profile
    claude = api.mod.pool.CLAUDE
    assert any(b["id"] == claude for b in api.get("/look")["providers"])
    monkeypatch.setattr(providers, "get_provider_profile", lambda p: None if p == claude else real(p))
    monkeypatch.setattr(api.mod.accounts, "_accounts", lambda *a: {"accounts": [], "total": 0, "auto": False, "live": False})
    assert claude not in [b["id"] for b in api.get("/look")["providers"]]


def test_hermes_diferente_e_dito_em_palavras(api, duas, monkeypatch):  # noqa: F811
    def sumiu(*a, **k):
        raise AttributeError("CredentialPool")
    monkeypatch.setattr(api.mod.pool, "switch", sumiu)
    r = api.post("/use", {"provider": CODEX, "account": "row:id-bia"})
    assert r == {"ok": False, "error": {"key": "other_hermes"}}


def test_o_claude_e_achado_pelo_caminho_que_a_pessoa_definiu(api, casa, monkeypatch):
    import providers
    outro = casa / "outro-claude"
    outro.write_text("#!/bin/sh\n")
    outro.chmod(0o755)
    monkeypatch.setenv("MEU_CLAUDE", str(outro))
    monkeypatch.setattr(providers, "get_provider_profile",
                        lambda p: SimpleNamespace(process_command_env_vars=("MEU_CLAUDE",), process_command="claude"))
    assert api.mod.who.cli() == str(outro)


@pytest.mark.skipif(sys.platform == "win32", reason="permissão de arquivo")
def test_a_ordem_guardada_nao_tem_email(comando, duas):  # noqa: F811
    comando.run("")
    guardado = comando._engine()[3]._listed_file()
    assert "@" not in guardado.read_text() and len(json.loads(guardado.read_text())) == 3
