"""A conta estoura no meio da conversa e ela segue na próxima. A ideia de seguir depois da recusa é do @shigaeff.

AIAgent, repetição, carga de plugins, o plugin e a leitura da pasta de login são os reais. Só o Claude é simulado.
"""
import importlib.util
import sys
import threading
import time
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace as N

import pytest
from conftest import AQUI, CHAVE, le
from test_conversa_aberta import casas, troca
from test_pool import chave, claudes, motor  # noqa: F401
from test_prova_descanso import login, perfil, poe, sem_rede  # noqa: F401

NOMES = ("ana", "bia", "leo")


def recusa(ate, janela="five_hour"):
    """O 429 como o provedor real o entrega; sem *janela*, o passageiro."""
    import directsdk
    return directsdk.ClaudeAPIError(
        "This request would exceed your account's rate limit. Please try again later.", 429,
        resets_at=round(ate) if janela else None,
        plan_window={"anthropic-ratelimit-unified-status": "rejected",
                     "anthropic-ratelimit-unified-representative-claim": janela,
                     "anthropic-ratelimit-unified-reset": str(round(ate))} if janela else None)


@pytest.fixture(autouse=True)
def gerente():
    import hermes_cli.plugins as p
    p._reset_plugin_managers_for_tests()
    yield
    p._reset_plugin_managers_for_tests()


@pytest.fixture
def mundo(claudes, motor, monkeypatch):  # noqa: F811
    """Três contas, a escolhida pela pasta, como fica com a troca automática ligada. ana está em uso."""
    sys.path.insert(0, str(AQUI / "directsdk"))
    import agent.account_usage as au
    import directsdk
    from providers import get_provider_profile
    pool, _ = motor
    (claudes.parent / "claude-leo").mkdir()
    (claudes.parent / "claude-leo/.claude.json").write_text("{}")
    poe(claudes, "leo", pool.CLAUDE, source="manual", access_token=f"{pool.DIR_PREFIX}{claudes.parent / 'claude-leo'}")
    agora = time.time()
    m = N(gastas=set(), pedidos=[], janela="five_hour", porta=None, h=claudes, pool=pool,
          ids={x: chave(pool, pool.CLAUDE, claudes, x) for x in NOMES}, uso=dict.fromkeys(NOMES, 40),
          renova={"ana": agora + 3600, "bia": agora + 5400, "leo": agora + 7200})

    def limites(provider, api_key=None, **k):
        nome = Path(str(api_key)).name.removeprefix("claude-")
        return N(plan="", unavailable_reason=None, windows=(N(
            label="Current session", used_percent=m.uso[nome], detail=None, scope="account",
            reset_at=datetime.fromtimestamp(m.renova[nome], UTC)),) if nome in m.uso else ())
    monkeypatch.setattr(au, "fetch_account_usage", limites)

    class Cliente(directsdk.Client):
        def create(self, **k):
            conta = login(self).removeprefix("claude-")
            m.pedidos.append((conta, k["model"], len(k["messages"])))
            if conta in m.gastas:
                if m.porta:
                    m.porta.wait(20)
                raise recusa(m.renova[conta], m.janela)
            msg = N(role="assistant", content=f"resposta por {conta}", tool_calls=None, reasoning_content=None)
            return N(id="x", model=k["model"], choices=[N(index=0, finish_reason="stop", message=msg)],
                     usage=N(prompt_tokens=5, completion_tokens=2, total_tokens=7))
    monkeypatch.setattr(type(get_provider_profile(CHAVE)), "create_client", lambda self, **k: Cliente(**k))
    troca(motor, m.ids["ana"])
    assert not any(pool.rows(pool.CLAUDE, x) for x in casas(claudes))
    for home in (claudes, claudes / "profiles/alfa"):
        instala(home)
    m.contas = lambda: [x[0] for x in m.pedidos]
    m.estado = lambda: le(claudes / "plugin-data/hermes-switchboard/auto-state.json")[CHAVE]
    m.liga = lambda **k: liga(motor, **k)
    m.em_uso = lambda home=claudes: next(n for n, i in m.ids.items() if i == pool.in_use(CHAVE, home))
    m.liga()
    return m


def instala(home):
    """Como nos perfis de verdade: um atalho para a cópia única, e o plugin ligado na configuração."""
    import yaml
    (home / "plugins").mkdir(exist_ok=True)
    (home / "plugins/hermes-switchboard").symlink_to(AQUI / "plugin")
    c = yaml.safe_load((home / "config.yaml").read_text())
    c["plugins"]["enabled"].append("hermes-switchboard")
    (home / "config.yaml").write_text(yaml.safe_dump(c))


def liga(motor, on=True, limit=95, order=(), skip=()):  # noqa: F811
    _, store = motor
    store.write_json(store.data_dir() / "auto.json", {CHAVE: {
        "on": on, "limit": limit, "back": False, "order": list(order), "skip": list(skip)}})


def conversa(m, home=None, **k):
    import hermes_cli.plugins as p
    from run_agent import AIAgent
    with perfil(home or m.h):
        p.discover_plugins()
        return AIAgent(provider=CHAVE, requested_provider=CHAVE, model="claude-opus", api_key="external-process",
                       base_url=f"process://{CHAVE}", quiet_mode=True, skip_context_files=True, skip_memory=True,
                       skip_background_review=True, enabled_toolsets=[], platform="cli", **k)


def fala(m, a, texto, antes=None, home=None):
    with perfil(home or m.h):
        return a.run_conversation(texto, conversation_history=antes)


@pytest.mark.parametrize("janela", ["five_hour", "seven_day", "seven_day_opus"])
def test_estourou_segue_na_outra_com_o_mesmo_modelo_e_historico(mundo, janela):
    a = conversa(mundo)
    r1 = fala(mundo, a, "primeira")
    mundo.gastas, mundo.janela = {"ana"}, janela
    t = time.time()
    r2 = fala(mundo, a, "segunda", r1["messages"])
    assert mundo.contas() == ["ana", "ana", "bia"] and r2["final_response"] == "resposta por bia"
    assert len({x[1] for x in mundo.pedidos}) == 1 and mundo.pedidos[1][2] == mundo.pedidos[2][2]
    assert sum(x["role"] == "user" for x in r2["messages"]) == 2
    assert time.time() - t < 30  # a hora de renovação que vem no erro não vira espera
    assert {mundo.em_uso(x) for x in casas(mundo.h)} == {"bia"}
    ultima = mundo.estado()["last"]
    assert (ultima["from"]["id"], ultima["to"]["id"]) == (mundo.ids["ana"], mundo.ids["bia"])  # o aviso da tela


def test_desligada_nao_faz_nada(mundo):
    mundo.liga(on=False)
    mundo.gastas = {"ana"}
    r = fala(mundo, conversa(mundo), "oi")
    assert r.get("failed") and set(mundo.contas()) == {"ana"} and mundo.em_uso() == "ana"


def test_429_passageiro_nao_troca(mundo):
    mundo.gastas, mundo.janela = {"ana"}, ""
    fala(mundo, conversa(mundo), "oi")
    assert set(mundo.contas()) == {"ana"} and mundo.em_uso() == "ana"


def test_quatro_conversas_juntas_uma_troca(mundo):
    mundo.gastas, mundo.porta = {"ana"}, threading.Barrier(4)
    a, saida = [conversa(mundo) for _ in range(4)], []
    ts = [threading.Thread(target=lambda x=x: saida.append(fala(mundo, x, "oi")["final_response"])) for x in a]
    [t.start() for t in ts]
    [t.join(90) for t in ts]
    assert sorted(mundo.contas()) == ["ana"] * 4 + ["bia"] * 4 and saida == ["resposta por bia"] * 4
    assert mundo.estado()["left"] == [mundo.ids["ana"]]


def test_segunda_cheia_vai_para_a_terceira_e_a_que_estourou_nao_volta(mundo):
    a = conversa(mundo)
    mundo.gastas = {"ana", "bia"}  # a leitura das duas está atrasada e ainda mostra 40%
    r = fala(mundo, a, "oi")
    assert mundo.contas() == ["ana", "bia", "leo"] and r["final_response"] == "resposta por leo"


def test_todas_cheias_para_e_mostra_o_limite(mundo):
    mundo.gastas, mundo.uso = set(NOMES), dict.fromkeys(NOMES, 100)
    r = fala(mundo, conversa(mundo), "oi")
    assert r.get("failed") and set(mundo.contas()) == {"ana"} and mundo.em_uso() == "ana"


def test_passa_do_percentual_so_quando_nao_ha_outra(mundo):
    mundo.liga(limit=50)
    mundo.gastas, mundo.uso = {"ana"}, {"ana": 40, "bia": 80, "leo": 45}
    fala(mundo, conversa(mundo), "oi")
    assert mundo.em_uso() == "leo"
    mundo.gastas = {"ana", "leo"}
    fala(mundo, conversa(mundo), "oi")
    assert mundo.em_uso() == "bia"


@pytest.mark.parametrize("ajuste,vai", [({"skip": ["bia"]}, "leo"), ({"order": ["leo", "bia"]}, "leo")])
def test_respeita_ordem_e_conta_excluida(mundo, ajuste, vai):
    mundo.liga(**{k: [mundo.ids[x] for x in v] for k, v in ajuste.items()})
    mundo.gastas = {"ana"}
    fala(mundo, conversa(mundo), "oi")
    assert mundo.contas() == ["ana", vai]


def test_com_modelo_reserva_tenta_antes_a_outra_conta(mundo, monkeypatch):
    from run_agent import AIAgent
    chamou = []
    monkeypatch.setattr(AIAgent, "_try_activate_fallback", lambda self, *a, **k: chamou.append(1) or False)
    a = conversa(mundo, fallback_model={"provider": "openrouter", "model": "outro"})
    a._fallback_chain = a._fallback_chain or [{"provider": "openrouter", "model": "outro"}]
    mundo.gastas = {"ana"}
    fala(mundo, a, "oi")
    assert not chamou and mundo.contas() == ["ana", "bia"]


def test_conversa_presa_a_outra_conta_nao_tira_a_que_esta_em_uso(mundo, motor):  # noqa: F811
    from hermes_switchboard_engine import auto
    troca(motor, mundo.ids["bia"])
    with perfil(mundo.h):
        assert auto.refused(CHAVE, mundo.ids["bia"], recusa(mundo.renova["ana"])) is False and mundo.em_uso() == "bia"
        assert auto.refused(CHAVE, mundo.ids["bia"], recusa(mundo.renova["bia"])) is True and mundo.em_uso() == "ana"


def test_sem_ler_a_propria_conta_troca_assim_mesmo(mundo):
    from hermes_switchboard_engine import auto, limits
    limits._kept.clear()
    mundo.renova["bia"] = mundo.renova["ana"]
    del mundo.uso["ana"]
    with perfil(mundo.h):
        assert auto.refused(CHAVE, mundo.ids["ana"], recusa(mundo.renova["ana"])) is True and mundo.em_uso() == "bia"


@pytest.mark.parametrize("cheias,vai", [({"ana"}, "bia"), ({"ana", "bia"}, "leo")])
def test_perfil_em_outra_conta_segue_para_a_dos_outros_se_ela_tem_espaco(mundo, motor, cheias, vai):  # noqa: F811
    pool, _ = motor
    troca(motor, mundo.ids["bia"])
    alfa = mundo.h / "profiles/alfa"
    pool._set(alfa, str((mundo.h.parent / "claude-ana").resolve()))
    assert (mundo.em_uso(alfa), mundo.em_uso()) == ("ana", "bia")
    mundo.gastas = cheias
    mundo.uso.update(dict.fromkeys(cheias - {"ana"}, 100))
    r = fala(mundo, conversa(mundo, alfa), "oi", home=alfa)
    assert r["final_response"] == f"resposta por {vai}" and {mundo.em_uso(x) for x in casas(mundo.h)} == {vai}


def test_quem_perde_a_corrida_repete_em_vez_de_mostrar_o_limite(mundo, motor, monkeypatch):  # noqa: F811
    from hermes_switchboard_engine import accounts, auto
    bloco, vezes = accounts.block, []

    def outra_conversa_troca_antes(provider):
        if not vezes:
            vezes.append(1)
            troca(motor, mundo.ids["leo"])
        return bloco(provider)
    monkeypatch.setattr(accounts, "block", outra_conversa_troca_antes)
    with perfil(mundo.h):
        assert auto.refused(CHAVE, mundo.ids["ana"], recusa(mundo.renova["ana"])) is True and mundo.em_uso() == "leo"


def test_dois_perfis_um_motor(mundo):
    alfa, saida = mundo.h / "profiles/alfa", []
    a, b = conversa(mundo), conversa(mundo, alfa)
    mundo.gastas, mundo.porta = {"ana"}, threading.Barrier(2)
    ts = [threading.Thread(target=lambda x=x, h=h: saida.append(fala(mundo, x, "oi", home=h)["final_response"]))
          for x, h in ((a, mundo.h), (b, alfa))]
    [t.start() for t in ts]
    [t.join(90) for t in ts]
    assert saida == ["resposta por bia"] * 2 and sorted(mundo.contas()) == ["ana", "ana", "bia", "bia"]


def raiz(nome):
    spec = importlib.util.spec_from_file_location(nome, AQUI / "plugin/__init__.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def pontos(m):
    p = {}
    m.register(N(on_unload=lambda f: f(), register_rpc=lambda *a: None, register_command=lambda *a, **k: None,
                 register_middleware=p.__setitem__, register_hook=p.__setitem__))
    return p["llm_execution"], p["transform_api_error_classification"]


def test_copias_do_plugin_dividem_o_motor(casa):
    um, dois = raiz("copia_um"), raiz("copia_dois")
    assert um._LOADING is dois._LOADING and um._shared() is dois._shared()


def test_um_vigia_por_processo(motor, monkeypatch):  # noqa: F811
    from hermes_switchboard_engine import auto
    monkeypatch.setattr(auto, "LOOK_S", 0.02)
    vigiam, fins = [], [threading.Event() for _ in range(3)]
    monkeypatch.setattr(auto, "_watch", lambda stop: (vigiam.append(stop), stop.wait(5)))
    fios = [threading.Thread(target=auto.watch, args=(f,)) for f in fins]
    [f.start() for f in fios]
    time.sleep(0.2)
    assert len(vigiam) == 1
    vigiam[0].set()
    time.sleep(0.2)
    assert len(vigiam) == 2  # saiu um, outro assume
    [f.set() for f in fins]
    [f.join(5) for f in fios]


def test_motor_quebrado_devolve_o_erro_original(monkeypatch):
    m = raiz("quebrado")
    monkeypatch.setattr(m, "_shared", lambda: N(auto=N(using=lambda p: "conta", refused=lambda *a: 1 / 0)))
    envia, classifica = pontos(m)
    erro = RuntimeError("limite")

    def cai(_):
        raise erro
    with pytest.raises(RuntimeError) as visto:
        envia({}, cai, provider=CHAVE)
    assert visto.value is erro and classifica(error=erro) is None
    monkeypatch.setattr(m, "_shared", lambda: 1 / 0)
    assert pontos(m)[0]({"a": 1}, lambda r: r, provider=CHAVE) == {"a": 1}


def test_em_processo_separado_nao_entra_no_caminho_das_mensagens(monkeypatch):
    monkeypatch.setenv("HERMES_PLUGIN_HOST_PROCESS", "1")
    with pytest.raises(KeyError):
        pontos(raiz("isolado"))


def test_outro_provedor_nem_carrega_o_motor(monkeypatch):
    m = raiz("outro")
    monkeypatch.setattr(m, "_shared", lambda: pytest.fail("carregou"))
    envia, _ = pontos(m)
    assert envia({"a": 1}, lambda r: r, provider="openai-codex") == {"a": 1}


@pytest.mark.parametrize("erro,vale", [
    (N(status_code=429, body={"resets_at": 60}, response=None), True),
    (N(status_code=429, body=None, response=N(headers={"anthropic-ratelimit-unified-status": "rejected",
                                                      "anthropic-ratelimit-unified-reset": 60})), True),
    (N(status_code=429, body=None, response=N(headers={"anthropic-ratelimit-unified-status": "allowed",
                                                      "anthropic-ratelimit-unified-reset": 60})), False),
    (N(status_code=429, body={"resets_at": -60}, response=None), False),
    (N(status_code=429, body="texto", response=None), False),
    (N(status_code=529, body={"resets_at": 60}, response=None), False),
    (RuntimeError("x"), False)])
def test_so_o_limite_do_plano_conta(motor, erro, vale):  # noqa: F811
    from hermes_switchboard_engine import auto
    for d, k in ((getattr(erro, "body", None), "resets_at"),
                 (getattr(getattr(erro, "response", None), "headers", None), "anthropic-ratelimit-unified-reset")):
        if isinstance(d, dict) and abs(d.get(k) or 1e9) == 60:
            d[k] = time.time() + d[k] * 10
    assert (auto.spent(erro) is not None) is vale


def test_vigia_le_no_hermes_de_muitos_perfis(mundo, monkeypatch):
    """O defeito de 28/12: fora de uma conversa o provedor recusava a leitura, e o vigia dormia calado."""
    import agent.account_usage as au
    from agent import secret_scope
    from hermes_switchboard_engine import auto, limits
    responde = au.fetch_account_usage

    def como_o_real(provider, api_key=None, **k):
        secret_scope.get_secret("ANTHROPIC_CUSTOM_HEADERS")  # sem perfil definido, isto recusa
        return responde(provider, api_key=api_key)
    monkeypatch.setattr(au, "fetch_account_usage", como_o_real)
    monkeypatch.setattr(secret_scope, "is_multiplex_active", lambda: True)
    with pytest.raises(secret_scope.UnscopedSecretError):
        como_o_real(CHAVE)
    limits._kept.clear()
    mundo.uso["ana"] = 99
    auto.step(CHAVE)
    assert mundo.em_uso() == "bia"


def test_vigia_sem_leitura_avisa_na_tela(mundo, monkeypatch):
    import agent.account_usage as au
    from hermes_switchboard_engine import auto, limits
    limits._kept.clear()
    monkeypatch.setattr(au, "fetch_account_usage", lambda *a, **k: N(plan="", windows=(), unavailable_reason="falhou"))
    monkeypatch.setattr(auto, "LOOK_S", 0.01)
    monkeypatch.setattr(auto, "NEAR_S", 0)
    fim = threading.Event()
    f = threading.Thread(target=auto.watch, args=(fim,))
    f.start()
    ate = time.time() + 15
    while not auto.changes() and time.time() < ate:
        time.sleep(0.05)
    fim.set()
    f.join(10)
    assert [x["failed"] for x in auto.changes()] == ["no_reading"]
