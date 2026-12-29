"""Troca automática: fila de quatro contas, percentual, ordem, volta e o vigia. Contas falsas, provedor nenhum é chamado."""
import threading
import time
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest
from conftest import le, par
from test_api import CODEX, modelo
from test_pool import claudes, motor  # noqa: F401
from test_prova_descanso import duas, poe, sem_rede  # noqa: F401

DIA = 86400


@pytest.fixture
def quatro(api, duas, monkeypatch):  # noqa: F811
    """ana (em uso), bia, leo e dora. uso[nome] = (usado, dias até renovar); None = sem leitura."""
    import agent.account_usage as au
    for nome in ("leo", "dora"):
        poe(duas, nome, **par(nome))
    chaves = {r["access_token"]: r["label"] for r in le(duas / "auth.json")["credential_pool"][CODEX]}
    chaves |= {par(n)["access_token"]: n for n in ("ana", "bia", "leo", "dora")}
    uso = {"ana": (50, 5), "bia": (10, 6), "leo": (10, 2), "dora": (10, 4)}
    pedidos = []

    def falsa(provider, api_key=None, **k):
        nome = chaves.get(api_key, "?")
        pedidos.append(nome)
        if uso.get(nome) is None:
            raise OSError("sem leitura")
        usado, dias, *rotulo = uso[nome]
        return SimpleNamespace(plan="", unavailable_reason=None, windows=(SimpleNamespace(
            label=rotulo[0] if rotulo else "Weekly", used_percent=usado, detail=None, scope="model" if rotulo else "account",
            reset_at=datetime.fromtimestamp(time.time() + dias * DIA, UTC)),))
    monkeypatch.setattr(au, "fetch_account_usage", falsa)
    for _, home in api.mod.store.profiles():
        modelo(home, "codex", "gpt-5")
    assert api.post("/use", {"provider": CODEX, "account": "row:id-ana"})["ok"]

    class Fila:
        pass
    f = Fila()
    f.uso, f.pedidos, f.casa = uso, pedidos, duas

    def liga(**mais):
        r = api.post("/auto", {"provider": CODEX, "on": True, "limit": 90, **mais})
        assert r["ok"], r
        return r["change"]

    def passo():
        api.mod.limits._kept.clear()
        return api.mod.auto.step(CODEX)

    def em_uso():
        b = api.mod.accounts.block(CODEX)
        a = api.mod.accounts.current(b)
        assert a["profiles"] == b["total"]
        return a["name"]
    f.liga, f.passo, f.em_uso = liga, passo, em_uso
    f.ultima = lambda: api.mod.auto.shown(CODEX)["last"]
    return f


def nomes(*n):
    return [f"row:id-{x}" for x in n]


def test_vem_desligada_e_desligada_nao_pergunta_nada(api, quatro):
    c = next(b for b in api.get("/look")["providers"] if b["id"] == CODEX)["change"]
    assert c == {"on": False, "limit": 95, "back": False, "order": [], "skip": [], "last": None}
    quatro.uso["ana"] = (100, 5)
    quatro.pedidos.clear()
    quatro.passo()
    assert quatro.em_uso() == "ana" and quatro.pedidos == [] and api.get("/stuck")["changes"] == []


def test_fica_na_atual_ate_o_percentual_e_passa_para_a_que_renova_antes(api, quatro):
    quatro.liga()
    quatro.uso["ana"] = (89.9, 5)
    quatro.pedidos.clear()
    quatro.passo()
    assert quatro.em_uso() == "ana" and set(quatro.pedidos) == {"ana"}  # longe do limite, as outras não são consultadas
    quatro.uso["ana"] = (90, 5)
    quatro.passo()
    assert quatro.em_uso() == "leo"
    u = quatro.ultima()
    assert (u["from"]["name"], u["to"]["name"], u["renewed"]) == ("ana", "leo", False)
    assert [x["to"]["name"] for x in api.get("/stuck")["changes"]] == ["leo"]


def test_percorre_a_fila_inteira_e_para_quando_ninguem_tem_folga(quatro):
    quatro.liga()
    visto = []
    for _ in range(4):
        visto.append(quatro.em_uso())
        quatro.uso[visto[-1]] = (95, quatro.uso[visto[-1]][1])
        quatro.passo()
    assert visto == ["ana", "leo", "dora", "bia"] and quatro.em_uso() == "bia"
    u = quatro.ultima()
    assert u["to"] is None and abs(u["back"] - time.time() - 2 * DIA) < 60  # leo é a primeira a voltar
    quatro.pedidos.clear()
    quatro.passo()
    assert set(quatro.pedidos) == {"bia"} and quatro.ultima()["at"] == u["at"]  # nem insiste com as cheias, nem repete o aviso
    quatro.uso["bia"] = (5, 6)
    quatro.passo()
    assert quatro.ultima() is None and quatro.em_uso() == "bia"


def test_ordem_do_usuario_e_conta_fora_da_fila(quatro):
    quatro.liga(order=nomes("ana", "bia", "leo", "dora"), skip=nomes("bia"))
    quatro.uso["ana"] = (95, 5)
    quatro.passo()
    assert quatro.em_uso() == "leo"
    quatro.liga(order=nomes("dora", "ana"))  # quem não está na ordem vai para o fim dela
    quatro.uso["leo"] = (95, 2)
    quatro.passo()
    assert quatro.em_uso() == "dora"


def test_quando_a_da_frente_renova_so_volta_se_o_usuario_pediu(api, quatro):
    ordem = nomes("ana", "bia", "leo", "dora")
    quatro.liga(order=ordem)
    quatro.uso["ana"] = (95, 5)
    quatro.passo()
    quatro.uso["bia"] = (95, 6)
    quatro.passo()
    assert quatro.em_uso() == "leo"
    quatro.uso["ana"] = quatro.uso["bia"] = (0, 7)
    quatro.passo()
    assert quatro.em_uso() == "leo"  # o padrão: fica até o limite
    quatro.liga(order=ordem, back=True)
    quatro.passo()
    assert quatro.em_uso() == "ana" and quatro.ultima()["renewed"]
    quatro.passo()
    assert quatro.em_uso() == "ana"


def test_sem_ordem_volta_para_a_primeira_que_ficou_para_tras(quatro):
    quatro.liga(back=True)
    for n in ("ana", "leo"):
        quatro.uso[n] = (95, 5)
        quatro.passo()
    assert quatro.em_uso() == "dora"
    quatro.liga(back=True)
    quatro.uso["leo"] = (0, 7)
    quatro.passo()
    assert quatro.em_uso() == "leo"
    quatro.liga(back=True)
    quatro.uso["ana"] = (0, 7)
    quatro.passo()
    assert quatro.em_uso() == "ana"


def test_escolha_do_usuario_nao_e_desfeita(api, quatro):
    """Ele escolhe uma conta acima do percentual, ou sai da primeira da fila: vale a escolha dele."""
    quatro.liga(back=True, order=nomes("ana", "bia", "leo", "dora"))
    quatro.uso["bia"] = (93, 6)
    assert api.post("/use", {"provider": CODEX, "account": "row:id-bia"})["ok"]
    quatro.passo()
    quatro.passo()
    assert quatro.em_uso() == "bia"
    quatro.uso["bia"] = (100, 6)  # acabou de verdade
    quatro.passo()
    assert quatro.em_uso() == "ana"


def test_sem_leitura_nao_troca_nem_e_escolhida(quatro):
    quatro.liga()
    quatro.uso["ana"] = None
    with pytest.raises(Exception, match="no_reading"):  # dito ao vigia, que avisa se persistir
        quatro.passo()
    assert quatro.em_uso() == "ana"
    quatro.uso["ana"], quatro.uso["leo"] = (95, 5), None
    quatro.passo()
    assert quatro.em_uso() == "dora"


def test_limite_de_um_modelo_so_conta_para_quem_o_usa(api, quatro):
    quatro.liga()
    quatro.uso["ana"] = (100, 5, "Fable week")
    quatro.passo()
    assert quatro.em_uso() == "ana"
    modelo(quatro.casa, "codex", "claude-fable")
    quatro.passo()
    assert quatro.em_uso() == "leo"


def test_descanso_dado_pelo_usuario_e_respeitado(api, quatro):
    quatro.liga()
    assert api.post("/rest", {"provider": CODEX, "account": "row:id-leo", "until": time.time() + DIA})["ok"]
    quatro.uso["ana"] = (95, 5)
    quatro.passo()
    assert quatro.em_uso() == "dora"
    quatro.uso["dora"] = (95, 5)
    quatro.passo()  # a troca anterior não apagou o descanso de leo
    assert quatro.em_uso() == "bia"
    quatro.liga()  # nem mexer nos ajustes
    quatro.uso["bia"] = (95, 5)
    quatro.passo()
    assert quatro.em_uso() == "bia"
    assert api.post("/rest", {"provider": CODEX, "account": "row:id-leo", "until": None})["ok"]
    quatro.passo()
    assert quatro.em_uso() == "leo"


def test_descanso_dado_antes_de_ligar_continua_valendo(api, quatro):
    assert api.post("/rest", {"provider": CODEX, "account": "row:id-leo", "until": time.time() + DIA})["ok"]
    quatro.liga()
    quatro.uso["ana"] = (95, 5)
    quatro.passo()
    assert quatro.em_uso() == "dora"


def test_descanso_sobrevive_a_troca_manual_antes_de_ligar(api, quatro):
    assert api.post("/rest", {"provider": CODEX, "account": "row:id-leo", "until": time.time() + DIA})["ok"]
    assert api.post("/use", {"provider": CODEX, "account": "row:id-bia"})["ok"]
    quatro.liga()
    quatro.uso["bia"] = (95, 5)
    quatro.passo()
    assert quatro.em_uso() == "dora"
    assert api.post("/use", {"provider": CODEX, "account": "row:id-leo"})["ok"]  # escolher a conta acaba com o descanso
    assert api.mod.auto._past(CODEX)["rests"] == {}


def test_descanso_sobrevive_a_troca_manual_com_varias_contas_livres(api, quatro):
    quatro.liga()
    for x in ("leo", "dora"):  # acordadas: com mais de uma livre, a troca manual não descansa as outras
        assert api.post("/rest", {"provider": CODEX, "account": f"row:id-{x}", "until": None})["ok"]
    assert api.post("/rest", {"provider": CODEX, "account": "row:id-leo", "until": time.time() + DIA})["ok"]
    assert api.post("/use", {"provider": CODEX, "account": "row:id-bia", "auto": True})["ok"]
    contas = {a["name"]: a["rests_until"] for a in api.mod.accounts.block(CODEX)["accounts"]}
    assert contas["leo"] and not contas["dora"]  # nem o rodízio do próprio Hermes a usa antes da hora
    quatro.passo()  # a escolha dele vale até este olhar
    quatro.uso["bia"] = (95, 5)
    quatro.passo()
    assert quatro.em_uso() == "dora"


def test_ligar_o_rodizio_do_hermes_libera_todas(api, quatro):
    for x in ("leo", "dora"):
        assert api.post("/rest", {"provider": CODEX, "account": f"row:id-{x}", "until": time.time() + DIA})["ok"]
    assert not api.mod.accounts.block(CODEX)["auto"]
    assert api.post("/use", {"provider": CODEX, "account": "row:id-ana", "auto": True})["ok"]
    b = api.mod.accounts.block(CODEX)
    assert b["auto"] and not any(a["rests_until"] for a in b["accounts"])


def test_o_usuario_foi_mais_rapido(api, quatro, monkeypatch):
    """Entre a leitura e a troca ele escolheu outra, ou desligou: nada é trocado por cima."""
    auto, pool = api.mod.auto, api.mod.pool
    quatro.liga()
    quatro.uso["ana"] = (95, 5)
    real = api.mod.limits.refuse_signed_out

    def no_meio(p, k):
        real(p, k)
        with api.mod.store.lock():
            pool.switch(CODEX, "row:id-bia")
    monkeypatch.setattr(auto.limits, "refuse_signed_out", no_meio)
    quatro.passo()
    assert quatro.em_uso() == "bia" and auto.shown(CODEX)["last"] is None


@pytest.mark.parametrize("outras", [10, 95])
@pytest.mark.parametrize("gesto", ["mesma conta", "percentual"])
def test_gesto_do_usuario_no_meio_do_olhar_vence(api, quatro, monkeypatch, gesto, outras):
    """Com ou sem conta para onde ir, o que ele fez enquanto as outras eram lidas não é trocado nem esquecido."""
    auto = api.mod.auto
    quatro.liga()
    quatro.uso["ana"] = (95, 5)
    for n in ("bia", "leo", "dora"):
        quatro.uso[n] = (outras, 3)
    real, feito = auto._with_room, []

    def no_meio(*a, **k):
        if not feito:
            feito.append(1)
            if gesto == "percentual":
                quatro.liga(limit=100)
            else:
                assert api.post("/use", {"provider": CODEX, "account": "row:id-ana"})["ok"]
        return real(*a, **k)
    monkeypatch.setattr(auto, "_with_room", no_meio)
    for _ in range(3):
        quatro.passo()
        assert quatro.em_uso() == "ana" and quatro.ultima() is None
    assert feito
    quatro.uso["ana"], quatro.uso["dora"] = (100, 5), (10, 3)
    api.mod.store.write_json(auto._past_file(), {CODEX: {**auto._past(CODEX), "wait": {}}})
    quatro.passo()
    assert quatro.em_uso() != "ana"


def test_ligar_tira_a_troca_do_proprio_hermes_e_confere_o_pedido(api, quatro):
    pool, accounts = api.mod.pool, api.mod.accounts
    with api.mod.store.lock():
        pool.switch(CODEX, "row:id-ana", rest_others=False)
    assert accounts.block(CODEX)["auto"]
    quatro.liga(skip=["row:id-bia", "row:nao-existe"])
    assert not accounts.block(CODEX)["auto"] and quatro.em_uso() == "ana"
    assert api.mod.auto.settings(CODEX)["skip"] == ["row:id-bia"]
    for ruim in (49, 101):
        r = api.post("/auto", {"provider": CODEX, "on": True, "limit": ruim})
        assert r["error"]["key"] == "bad_percent"
    assert api.post("/auto", {"provider": "nada", "on": True})["error"]["key"] == "account_gone"
    assert api.mod.serve("/auto", {"provider": CODEX, "on": False})["change"]["on"] is False
    assert api.mod.serve("/auto", {"provider": CODEX})["error"]["key"] == "unexpected"


def test_um_vigia_por_mac_e_ele_para_quando_o_plugin_sai(api, quatro, monkeypatch):
    auto = api.mod.auto
    monkeypatch.setattr(auto, "LOOK_S", 0.02)
    passos = []
    monkeypatch.setattr(auto, "step", lambda p: passos.append(threading.current_thread().name) or 0)
    fins = [threading.Event(), threading.Event()]
    fios = [threading.Thread(target=auto.watch, args=(f,), name=f"v{i}") for i, f in enumerate(fins)]
    for f in fios:
        f.start()
    time.sleep(0.2)
    assert passos == []  # desligada
    quatro.liga()
    time.sleep(0.3)
    dono = set(passos)
    assert len(dono) == 1
    i = int(dono.pop()[1])
    fins[i].set()
    fios[i].join(5)
    passos.clear()
    time.sleep(0.3)
    assert set(passos) == {f"v{1 - i}"}  # o outro Hermes assume
    fins[1 - i].set()
    fios[1 - i].join(5)
    assert not any(f.is_alive() for f in fios)


def test_claude_fica_com_quem_alcanca_as_chaves(api, quatro, monkeypatch):
    auto, pool = api.mod.auto, api.mod.pool
    monkeypatch.setattr(auto, "LOOK_S", 0.02)
    monkeypatch.setattr(auto.who, "locked", lambda: True)
    api.mod.store.write_json(auto._file(), {pool.CLAUDE: {"on": True}, CODEX: {"on": True}})
    passos, fim = [], threading.Event()
    monkeypatch.setattr(auto, "step", lambda p: passos.append(p) or 0)
    f = threading.Thread(target=auto.watch, args=(fim,))
    f.start()
    time.sleep(0.2)
    fim.set()
    f.join(5)
    assert set(passos) == {CODEX}


def test_claude_com_tres_pastas_troca_pela_configuracao(api, claudes, casa, motor, monkeypatch):  # noqa: F811
    import agent.account_usage as au
    pool, _ = motor
    chave, auto = pool.CLAUDE, api.mod.auto
    b = api.mod.accounts.block(chave)
    assert len(b["accounts"]) >= 3
    primeira, *outras = [a["id"] for a in b["accounts"] if a["signed_in"]]
    assert api.post("/use", {"provider": chave, "account": primeira})["ok"]
    cheia = {primeira}

    def falsa(provider, api_key=None, **k):
        quem = pool.folder_key(str(api_key).removeprefix(pool.DIR_PREFIX))
        return SimpleNamespace(plan="", unavailable_reason=None, windows=(SimpleNamespace(
            label="Current week", used_percent=97 if quem in cheia else 3, detail=None, scope="account",
            reset_at=datetime.fromtimestamp(time.time() + DIA, UTC)),))
    monkeypatch.setattr(au, "fetch_account_usage", falsa)
    api.mod.limits._kept.clear()
    assert api.post("/auto", {"provider": chave, "on": True, "order": [primeira, *reversed(outras)]})["ok"]
    auto.step(chave)
    a = api.mod.accounts.current(api.mod.accounts.block(chave))
    assert a["id"] == outras[-1] and not api.mod.pool.pending()
