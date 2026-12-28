"""O motor da 2.0 contra a fila real do Hermes: trocar, desfazer, recuperar e descansar."""
import itertools
import json
import time

import pytest
from conftest import le, par
from test_prova_descanso import duas, escolhe, fila, poe, sem_rede  # noqa: F401

CODEX = "openai-codex"


@pytest.fixture
def motor(casa):
    from hermes_switchboard_engine import pool, store
    return pool, store


def ordem(home, prov=CODEX):
    return [(e.id, e.last_status, e.last_error_reason) for e in fila(home, prov).entries()]


def tokens(home, prov=CODEX):
    return {x["id"]: (x["access_token"], x.get("refresh_token")) for x in le(home / "auth.json")["credential_pool"].get(prov, [])}


@pytest.fixture
def claudes(h, casa, motor):
    """A raiz com duas contas; alfa só com a primeira; beta e gama sem nenhuma."""
    pool, _ = motor
    pastas = {}
    for quem in ("ana", "bia"):
        pastas[quem] = casa / f"claude-{quem}"
        pastas[quem].mkdir()
        (pastas[quem] / ".claude.json").write_text("{}")
        poe(h, quem, pool.CLAUDE, source="manual", access_token=f"claude-config-dir:{pastas[quem]}")
    poe(h / "profiles/alfa", "ana", pool.CLAUDE, source="manual", access_token=f"claude-config-dir:{pastas['ana']}")
    return h


def chave(pool, prov, home, nome):
    return next(pool.account_key(r) for r in pool.rows(prov, home) if r.label == nome)


def test_troca_openai_em_todos_e_volta(duas, motor):  # noqa: F811
    pool, store = motor
    antes = tokens(duas)
    with store.lock():
        r = pool.switch(CODEX, "row:id-bia")
    assert escolhe(duas) == escolhe(duas / "profiles/beta") == "bia" and r["changed"] >= 1
    with store.lock():
        pool.switch(CODEX, "row:id-ana")
    assert escolhe(duas) == "ana" and tokens(duas) == antes
    assert not (store.data_dir() / "switch-in-progress.json").exists()


def test_perfil_com_outra_conta_propria_e_avisado_e_nao_muda(duas, motor):  # noqa: F811
    pool, store = motor
    gama = duas / "profiles/gama"
    d = le(gama / "auth.json")
    d["providers"], d["credential_pool"][CODEX] = {}, [
        {"id": "id-leo", "label": "leo", "auth_type": "oauth", "source": "manual:device_code", "priority": 0, **par("leo")}]
    (gama / "auth.json").write_text(json.dumps(d))
    with store.lock():
        r = pool.switch(CODEX, "row:id-bia")
    assert r["apart"] == ["gama"] and escolhe(gama) == "leo"


def test_troca_claude_chega_a_perfil_sem_a_conta(claudes, motor):
    pool, store = motor
    with store.lock():
        r = pool.switch(pool.CLAUDE, chave(pool, pool.CLAUDE, claudes, "bia"))
    assert r["apart"] == [] and r["changed"] == 4
    for home in (claudes, *(claudes / "profiles" / p for p in ("alfa", "beta", "gama"))):
        assert escolhe(home, pool.CLAUDE) == "bia"


@pytest.mark.parametrize("passo", [1, 2, 3])
def test_falha_no_meio_devolve_todos(claudes, motor, monkeypatch, passo):
    pool, store = motor
    homes = [claudes, *(claudes / "profiles" / p for p in ("alfa", "beta", "gama"))]
    antes = [ordem(x, pool.CLAUDE) for x in homes]
    original, vezes = pool._put_first, []

    def quebra(*a):
        vezes.append(1)
        if len(vezes) == passo:
            raise OSError("disco")
        return original(*a)
    monkeypatch.setattr(pool, "_put_first", quebra)
    with store.lock(), pytest.raises(store.Refused) as e:
        pool.switch(pool.CLAUDE, chave(pool, pool.CLAUDE, claudes, "bia"))
    assert e.value.key == "switch_failed"
    assert [ordem(x, pool.CLAUDE) for x in homes] == antes


def test_queda_no_meio_volta_na_proxima_abertura(claudes, motor, monkeypatch):
    pool, store = motor
    homes = [claudes, *(claudes / "profiles" / p for p in ("alfa", "beta", "gama"))]
    antes = [ordem(x, pool.CLAUDE) for x in homes]
    original, vezes = pool._put_first, []

    def morre(*a):
        vezes.append(1)
        if len(vezes) == 3:
            raise KeyboardInterrupt
        return original(*a)
    monkeypatch.setattr(pool, "_put_first", morre)
    with store.lock(), pytest.raises(KeyboardInterrupt):
        pool.switch(pool.CLAUDE, chave(pool, pool.CLAUDE, claudes, "bia"))
    assert [ordem(x, pool.CLAUDE) for x in homes] != antes
    with store.lock():
        assert pool.recover() == "recovered"
        assert pool.recover() == ""
    assert [ordem(x, pool.CLAUDE) for x in homes] == antes


def test_castigo_de_verdade_sobrevive_a_troca_desfeita(duas, motor, monkeypatch):  # noqa: F811
    pool, store = motor
    fim = time.time() + 3600
    pool._bench(CODEX, duas, "id-ana", "rate_limit", fim, 429)
    monkeypatch.setattr(pool, "in_use", lambda prov, home: "")
    with store.lock(), pytest.raises(store.Refused):
        pool.switch(CODEX, "row:id-bia")
    ana = next(e for e in fila(duas).entries() if e.id == "id-ana")
    assert ana.last_error_reason == "rate_limit" and abs(ana.last_error_reset_at - fim) < 2 and ana.last_error_code == 429


def test_diario_sem_credencial_e_uma_troca_por_vez(duas, motor, monkeypatch):  # noqa: F811
    pool, store = motor
    visto = []
    original = pool._put_first
    monkeypatch.setattr(pool, "_put_first", lambda *a: (visto.append(pool._journal().read_text()), original(*a)))
    with store.lock():
        pool.switch(CODEX, "row:id-bia")
        with pytest.raises(store.Refused) as e, store.lock():
            pass
    assert e.value.key == "busy" and visto
    assert not any(t in x for x in visto for t in ("eyJ", "rt-", "access_token"))


def test_descanso_com_hora_e_recusa_para_a_conta_em_uso(duas, motor):  # noqa: F811
    pool, store = motor
    with store.lock():
        with pytest.raises(store.Refused) as e:
            pool.rest(CODEX, "row:id-ana", time.time() + 60)
        assert e.value.key == "rest_in_use"
        pool.rest(CODEX, "row:id-bia", time.time() + 60)
        assert pool.rests_until(pool.rows(CODEX, duas)[1])
        pool.rest(CODEX, "row:id-bia", None)
    assert pool.rests_until(pool.rows(CODEX, duas)[1]) is None


def test_deixar_o_hermes_alternar_solta_as_outras(duas, motor):  # noqa: F811
    pool, store = motor
    with store.lock():
        pool.switch(CODEX, "row:id-bia")
        pool.switch(CODEX, "row:id-bia", rest_others=False)
    assert all(pool.rests_until(r) is None for r in pool.rows(CODEX, duas))


def _morre_no_meio(pool, store, home, monkeypatch):
    original, vezes = pool._put_first, []

    def morre(*a):
        vezes.append(1)
        if len(vezes) == 2:
            raise KeyboardInterrupt
        return original(*a)
    with monkeypatch.context() as m, store.lock(), pytest.raises(KeyboardInterrupt):
        m.setattr(pool, "_put_first", morre)
        pool.switch(pool.CLAUDE, chave(pool, pool.CLAUDE, home, "bia"))


@pytest.mark.parametrize("some", ["_journal", "_journal_copy"])
def test_um_diario_estragado_e_a_copia_desfaz_a_troca(claudes, motor, monkeypatch, some):
    pool, store = motor
    homes = [claudes, *(claudes / "profiles" / p for p in ("alfa", "beta", "gama"))]
    antes = [ordem(x, pool.CLAUDE) for x in homes]
    _morre_no_meio(pool, store, claudes, monkeypatch)
    getattr(pool, some)().write_text("{pela met")
    with store.lock():
        assert pool.recover() == "recovered"
    assert [ordem(x, pool.CLAUDE) for x in homes] == antes and not pool.pending()


@pytest.mark.parametrize("ruim", ["{pela met", "[]", '{"x": 1}', '{"provider": "p", "before": {"default": 5}}',
                                  '{"provider": "p", "before": {"default": {"order": [], "bench": {"a": 1}}}}'])
def test_os_dois_diarios_estragados_avisam_e_nao_travam(duas, motor, ruim):  # noqa: F811
    pool, store = motor
    for p in (pool._journal(), pool._journal_copy()):
        p.write_text(ruim)
    with store.lock():
        assert pool.recover() == "recover_lost" and not pool.pending()
        assert len(list(store.data_dir().glob("*.damaged"))) == 2
        pool.switch(CODEX, "row:id-bia")
    assert escolhe(duas) == "bia"


def test_a_conta_mostrada_e_a_que_o_hermes_escolhe(duas, motor):  # noqa: F811
    """A tela lê sem carregar a fila; aqui a conta dela é comparada com a escolha do próprio Hermes."""
    pool, _ = motor
    poe(duas, "leo", **par("leo"))
    agora = time.time()
    casos = [{}, {"id-ana": (agora + 600, 429)}, {"id-ana": (agora - 5, 429)},
             {"id-ana": (agora + 600, 429), "id-bia": (agora + 9, 401)},
             {"id-ana": (None, 429)}, {"id-ana": (None, 401)}]
    for caso in casos:
        for r in pool.rows(CODEX, duas):
            pool._free(CODEX, duas, r.id)
        for quem, (fim, cod) in caso.items():
            pool._bench(CODEX, duas, quem, "rate_limit", fim, cod)
        achadas = pool.rows(CODEX, duas)
        assert pool.shown(CODEX, duas, achadas) == pool.in_use(CODEX, duas), caso


@pytest.mark.parametrize("ate", [float("nan"), float("inf"), 1e13, 5])
def test_descanso_so_aceita_hora_a_frente(duas, motor, ate):  # noqa: F811
    pool, store = motor
    antes = (duas / "auth.json").read_bytes()
    with store.lock(), pytest.raises(store.Refused) as e:
        pool.rest(CODEX, "row:id-bia", ate)
    assert e.value.key == "rest_past" and (duas / "auth.json").read_bytes() == antes


def _estados():
    agora = time.time()
    yield {}
    yield {"last_status": "dead", "last_status_at": agora}
    for cod, idade in itertools.product((None, 401, 402, 403, 429), (20, 200, 1500, 4000)):
        base = {"last_status": "exhausted", "last_error_code": cod, "last_status_at": agora - idade}
        yield base
        for motivo in ("billing", "billing_unverified"):
            yield {**base, "failure_reason": motivo}
        for vezes in (None, 1, 2, 3, 9):
            yield {**base, "cooldown_kind": "transient", "transient_strikes": vezes}
    for ate in (agora + 500, agora - 500):
        yield {"model_cooldowns": {"modelo-x": ate}}
        yield {"model_cooldowns": {"modelo-x": ate}, "model_cooldown_kinds": {"modelo-x": "entitlement"}}
    for fim in (agora + 500, agora - 500, (agora + 500) * 1000, "-5", float("nan"),
                "2001-01-01T00:00:00+00:00", "2099-01-01T00:00:00+00:00"):
        yield {"last_status": "exhausted", "last_error_code": 429, "last_status_at": agora - 20, "last_error_reset_at": fim}


def test_a_regra_copiada_e_a_do_hermes(claudes, motor):
    """Todo estado que uma conta pode ter: sozinha, ou ao lado de uma livre, de uma morta e de uma em castigo."""
    pool, _ = motor
    arq = claudes / "auth.json"
    molde = le(arq)
    limpas = [{k: v for k, v in x.items() if not k.startswith("last_")} for x in molde["credential_pool"][pool.CLAUDE]]
    vizinhas = [None, {}, {"last_status": "dead", "last_status_at": time.time()},
                {"last_status": "exhausted", "last_error_code": 429, "last_status_at": time.time() - 200}]
    erradas, total = [], 0
    for meu, dela in itertools.product(_estados(), vizinhas):
        molde["credential_pool"][pool.CLAUDE] = [{**limpas[0], **meu}] + ([] if dela is None else [{**limpas[1], **dela}])
        arq.write_text(json.dumps(molde))
        visto = pool.shown(pool.CLAUDE, claudes, pool.rows(pool.CLAUDE, claudes))
        total += 1
        if visto != pool.in_use(pool.CLAUDE, claudes):
            erradas.append((meu, dela))
    assert total > 600 and not erradas, (len(erradas), erradas[:3])


def test_castigo_vencido_nao_vira_descanso_sem_fim_no_desfazer(duas, motor, monkeypatch):  # noqa: F811
    pool, store = motor
    pool._bench(CODEX, duas, "id-ana", "rate_limit", time.time() - 5, 429)
    monkeypatch.setattr(pool, "in_use", lambda prov, home: "")
    with store.lock(), pytest.raises(store.Refused):
        pool.switch(CODEX, "row:id-bia")
    assert not any(pool.rests_until(r) for r in pool.rows(CODEX, duas))


def test_descanso_recusado_em_um_perfil_nao_muda_nenhum(claudes, motor):
    pool, store = motor
    bia = chave(pool, pool.CLAUDE, claudes, "bia")
    pasta = next(pool.folder(r) for r in pool.rows(pool.CLAUDE, claudes) if r.label == "bia")
    poe(claudes / "profiles/gama", "bia", pool.CLAUDE, source="manual", access_token=f"claude-config-dir:{pasta}")
    with store.lock(), pytest.raises(store.Refused):
        pool.rest(pool.CLAUDE, bia, time.time() + 600)
    assert not any(pool.rests_until(r) for r in pool.rows(pool.CLAUDE, claudes))


def _copia_propria(duas, prov, caso):  # noqa: F811
    """gama tem uma cópia só dela das contas da raiz, com os mesmos ids, como o Hermes grava num perfil no limite."""
    def linha(nome, prio):
        login = par(nome) if prov == CODEX else {"access_token": f"chave-{nome}"}
        tipo = ("oauth", "manual:device_code") if prov == CODEX else ("api_key", "manual")
        return {"id": f"id-{nome}", "label": nome, "priority": prio, "auth_type": tipo[0], "source": tipo[1], **login}
    raiz = [linha("ana", 0), linha("bia", 1), linha("leo", 2)]
    copia = {"identica": raiz, "outra_ordem": [{**raiz[2], "priority": 0}, {**raiz[1], "priority": 1}, {**raiz[0], "priority": 2}],
             "so_parte": [{**raiz[2], "priority": 0}, {**raiz[1], "priority": 1}]}[caso]
    for home, linhas in ((duas, raiz), (duas / "profiles/gama", copia)):
        d = le(home / "auth.json")
        d["providers"], d["credential_pool"][prov] = {}, linhas
        (home / "auth.json").write_text(json.dumps(d))


def test_a_lista_de_login_de_uso_unico_e_a_do_hermes(motor):
    from hermes_cli.auth_oauth_grants import SINGLE_USE_REFRESH_POOL_PROVIDERS, uses_single_use_refresh_grants
    pool, _ = motor
    for p in (*SINGLE_USE_REFRESH_POOL_PROVIDERS, "opencode-go", "kimi-coding", "minimax-oauth", "qwen-oauth", pool.CLAUDE):
        assert pool.one_use(p) == uses_single_use_refresh_grants(p), p


def test_perfil_com_login_so_dele_e_copias_da_raiz(duas, motor):  # noqa: F811
    """O caso das 34 divergências da quinta auditoria: o Hermes apaga as cópias e fica só com o login do perfil."""
    pool, store = motor
    _copia_propria(duas, CODEX, "identica")
    d = le(duas / "profiles/gama/auth.json")
    dora = {"id": "id-dora", "label": "dora", "priority": 3, "auth_type": "oauth", "source": "manual:device_code", **par("dora")}
    d["credential_pool"][CODEX].append(dora)
    (duas / "profiles/gama/auth.json").write_text(json.dumps(d))
    gama = next(found for name, _, found in pool.owners(CODEX) if name == "gama")
    assert pool.shown(CODEX, duas / "profiles/gama", gama) == "row:id-dora"
    assert escolhe(duas / "profiles/gama") == "dora"
    with store.lock():
        assert pool.switch(CODEX, "row:id-bia") == {"changed": 3, "apart": ["gama"]}
    assert [escolhe(home) for _, home in store.profiles()] == ["bia", "bia", "bia", "dora"]


COPIAS = pytest.mark.parametrize("caso", ["identica", "outra_ordem", "so_parte"])
PLANOS = pytest.mark.parametrize("prov", [CODEX, "opencode-go"])


@PLANOS
@COPIAS
def test_copia_da_raiz_em_um_perfil_aparece_e_troca_como_o_hermes_a_usa(duas, motor, prov, caso):  # noqa: F811
    pool, store = motor
    from hermes_switchboard_engine import accounts
    _copia_propria(duas, prov, caso)

    def contagem():
        return {a["name"]: a["profiles"] for b in accounts.state() if b["id"] == prov for a in b["accounts"] if a["profiles"]}

    def hermes():
        nomes = [escolhe(home, prov) for _, home in store.profiles()]
        return {n: nomes.count(n) for n in nomes}
    visto = contagem()
    assert visto == hermes(), "antes da troca"
    with store.lock():
        r = pool.switch(prov, "row:id-bia")
    assert (hermes(), contagem(), r) == ({"bia": 4}, {"bia": 4}, {"changed": 4, "apart": []})


@PLANOS
@COPIAS
def test_copia_da_raiz_volta_inteira_se_a_troca_falhar(duas, motor, monkeypatch, prov, caso):  # noqa: F811
    pool, store = motor
    _copia_propria(duas, prov, caso)
    antes = [escolhe(home, prov) for _, home in store.profiles()]
    real = pool.in_use
    with monkeypatch.context() as m, store.lock(), pytest.raises(store.Refused) as e:
        m.setattr(pool, "in_use", lambda p, home: "" if home.name == "gama" or home == duas else real(p, home))
        pool.switch(prov, "row:id-bia")
    assert e.value.key == "not_confirmed" and not pool.pending()
    assert [escolhe(home, prov) for _, home in store.profiles()] == antes


@PLANOS
@COPIAS
def test_descanso_vale_tambem_na_copia_da_raiz(duas, motor, prov, caso):  # noqa: F811
    pool, store = motor
    _copia_propria(duas, prov, caso)

    def descansando():
        return [any(r.id == "id-bia" and pool.rests_until(r) for r in fila(home, prov).entries()) for _, home in store.profiles()]
    with store.lock():
        pool.rest(prov, "row:id-bia", time.time() + 600)
    assert all(descansando())
    with store.lock():
        pool.rest(prov, "row:id-bia", None)
    assert not any(descansando())


def test_a_conta_em_uso_segue_o_modelo_de_cada_perfil(duas, motor):  # noqa: F811
    """ana está no limite do modelo-x. Quem usa outro modelo segue nela, com fila própria ou com a da raiz."""
    pool, _ = motor
    from hermes_switchboard_engine import accounts
    modelos = {"default": "modelo-y", "alfa": "modelo-x", "beta": "modelo-y", "gama": "modelo-x"}
    homes = dict(pool.store.profiles())
    d = le(duas / "auth.json")
    next(x for x in d["credential_pool"][CODEX] if x["id"] != "id-bia")["model_cooldowns"] = {"modelo-x": time.time() + 900}
    d["credential_pool"][CODEX].sort(key=lambda x: x["id"] == "id-bia")
    for i, x in enumerate(d["credential_pool"][CODEX]):
        x["priority"] = i
    (duas / "auth.json").write_text(json.dumps(d))
    (duas / "profiles/gama/auth.json").write_text(json.dumps(d))
    for nome, modelo in modelos.items():
        (homes[nome] / "config.yaml").write_text(f"model:\n  provider: {CODEX}\n  default: {modelo}\n")
    contas = {a["id"]: a["profiles"] for b in accounts.state() if b["id"] == CODEX for a in b["accounts"]}
    raiz = pool.rows(CODEX, duas)
    visto, hermes = {}, {}
    for nome, home in homes.items():
        visto[nome] = pool.shown(CODEX, home, pool.rows(CODEX, home) or raiz)
        with pool.store.scope(home):
            hermes[nome] = pool.account_key(pool._pool(CODEX, home).select(model=modelos[nome]))
        assert pool.in_use(CODEX, home) == hermes[nome], nome
    assert visto == hermes and len(set(hermes.values())) == 2
    assert contas == {k: list(hermes.values()).count(k) for k in contas}


def test_descanso_recusa_a_conta_que_so_um_perfil_que_herda_esta_usando(duas, motor):  # noqa: F811
    """A raiz usa bia, porque ana está no limite do modelo-x. alfa herda a fila, pede outro modelo e usa ana."""
    pool, store = motor
    d = le(duas / "auth.json")
    next(x for x in d["credential_pool"][CODEX] if x["id"] == "id-ana")["model_cooldowns"] = {"modelo-x": time.time() + 900}
    (duas / "auth.json").write_text(json.dumps(d))
    for nome, home in store.profiles():
        modelo = "modelo-y" if nome == "alfa" else "modelo-x"
        (home / "config.yaml").write_text(f"model:\n  provider: {CODEX}\n  default: {modelo}\n")
    usos = pool.uses(CODEX, pool.owners(CODEX))
    assert usos["default"] == "row:id-bia" and usos["alfa"] == "row:id-ana"
    for conta in ("row:id-ana", "row:id-bia"):
        with store.lock(), pytest.raises(store.Refused) as e:
            pool.rest(CODEX, conta, time.time() + 600)
        assert e.value.key == "rest_in_use"
    assert not any(pool.rests_until(r) for r in pool.rows(CODEX, duas))


def test_copia_com_o_mesmo_token_e_outro_id_e_a_conta_da_raiz(duas, motor):  # noqa: F811
    pool, store = motor
    d, s = le(duas / "auth.json"), duas / "profiles/gama/auth.json"
    d["providers"] = {}
    (duas / "auth.json").write_text(json.dumps(d))
    linha = {**next(x for x in d["credential_pool"][CODEX] if x["id"] == "id-bia"), "id": "outro", "refresh_token": "rt-velho"}
    s.write_text(json.dumps({**le(s), "providers": {}, "credential_pool": {CODEX: [linha]}}))
    assert "gama" not in [n for n, _, _ in pool.owners(CODEX)]
    assert pool.uses(CODEX, pool.owners(CODEX))["gama"] == pool.in_use(CODEX, duas / "profiles/gama")


def test_o_limite_de_um_modelo_volta_no_desfazer_e_ao_sair_do_descanso(duas, motor, monkeypatch):  # noqa: F811
    pool, store = motor
    fim = time.time() + 900

    def limites(poe_=None):
        d = le(duas / "auth.json")
        x = next(x for x in d["credential_pool"][CODEX] if x["id"] == "id-bia")
        if poe_:
            x.update(poe_)
            (duas / "auth.json").write_text(json.dumps(d))
        return x.get("model_cooldowns") or {}, x.get("model_cooldown_kinds") or {}
    limites({"model_cooldowns": {"x": fim, "z": fim + 9e6}, "model_cooldown_kinds": {"x": "window", "z": "entitlement"}})
    with monkeypatch.context() as m, store.lock(), pytest.raises(store.Refused):
        m.setattr(pool, "in_use", lambda prov, home: "")
        pool.switch(CODEX, "row:id-bia")
    ate, tipos = limites()
    assert abs(ate["x"] - fim) < 2 and ate["z"] > fim + 8e6 and tipos == {"x": "window", "z": "entitlement"}
    with store.lock():
        pool.rest(CODEX, "row:id-bia", time.time() + 600)
        pool.rest(CODEX, "row:id-bia", None)
    assert set(limites()[0]) == {"x", "z"} and not pool.pending()


def test_conta_morta_so_volta_com_login_novo(duas, motor):  # noqa: F811
    pool, store = motor
    d = le(duas / "auth.json")
    next(x for x in d["credential_pool"][CODEX] if x["id"] == "id-bia")["last_status"] = "dead"
    (duas / "auth.json").write_text(json.dumps(d))
    for acao in (lambda: pool.switch(CODEX, "row:id-bia"), lambda: pool.rest(CODEX, "row:id-bia", None),
                 lambda: pool.rest(CODEX, "row:id-bia", time.time() + 600)):
        with store.lock(), pytest.raises(store.Refused) as e:
            acao()
        assert e.value.key == "signed_out"
    assert next(r for r in pool.rows(CODEX, duas) if r.id == "id-bia").last_status == "dead" and not pool.pending()


def test_tirar_do_descanso_nao_apaga_o_limite_que_o_provedor_deu(duas, motor):  # noqa: F811
    pool, store = motor
    pool._bench(CODEX, duas, "id-bia", "rate_limit", time.time() + 600, 429)
    with store.lock():
        pool.rest(CODEX, "row:id-bia", None)
    assert next(r for r in pool.rows(CODEX, duas) if r.id == "id-bia").last_status == "exhausted"
