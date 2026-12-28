"""A troca do Claude vale na próxima mensagem da conversa aberta. Cliente e ajuste são os do provedor real."""
import json
import sys
from pathlib import Path

import pytest
from conftest import le
from test_pool import chave, claudes, motor, ordem  # noqa: F401
from test_prova_descanso import escolhe, login, perfil, poe, sem_rede  # noqa: F401


@pytest.fixture
def cliente():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "directsdk"))
    import directsdk
    return directsdk.Client


def casas(h):
    return [h, *(h / "profiles" / p for p in ("alfa", "beta", "gama"))]


def troca(motor, para, **k):  # noqa: F811
    pool, store = motor
    with store.lock():
        return pool.switch(pool.CLAUDE, para, **k)


def respondem(h, c):
    achado = set()
    for home in casas(h):
        with perfil(home):
            achado.add(login(c))
    return achado


def fotos(motor, h):  # noqa: F811
    """Tudo o que a troca pode mudar: linhas inteiras da fila e o config.yaml, byte a byte."""
    pool, _ = motor
    return [([{k: v for k, v in r.to_dict().items() if v is not None} for r in pool.rows(pool.CLAUDE, x)],
             (x / "config.yaml").read_text()) for x in casas(h)]


def test_conversa_aberta_segue_cada_troca(claudes, motor, cliente):  # noqa: F811
    pool, store = motor
    ana, bia = (chave(pool, pool.CLAUDE, claudes, x) for x in ("ana", "bia"))
    de_antes = cliente(api_key=pool.DIR_PREFIX + str(claudes.parent / "claude-ana"))
    troca(motor, bia)
    aberta = cliente(api_key=None)  # sem linha na fila o Hermes não entrega chave
    assert respondem(claudes, aberta) == {"claude-bia"}
    assert respondem(claudes, de_antes) == {"claude-ana"}  # aberta sobre uma linha: por isso a tela manda abrir outra
    for conta, nome in ((ana, "claude-ana"), (bia, "claude-bia"), (ana, "claude-ana")):
        assert troca(motor, conta)["changed"] == 4
        assert respondem(claudes, aberta) == {nome}
    assert not any(pool.rows(pool.CLAUDE, x) for x in casas(claudes))
    assert "# comentário do usuário" in (claudes / "config.yaml").read_text()
    assert set(pool.folders(pool.owners(pool.CLAUDE))) >= {ana, bia}


def test_ligar_a_troca_sozinha_devolve_as_contas_a_fila_e_desligar_tira(claudes, motor, cliente):  # noqa: F811
    pool, _ = motor
    ana, bia = (chave(pool, pool.CLAUDE, claudes, x) for x in ("ana", "bia"))
    troca(motor, bia)
    troca(motor, ana, rest_others=False)
    for home in casas(claudes):
        assert {pool.account_key(r) for r in pool.rows(pool.CLAUDE, home)} >= {ana, bia}
        assert escolhe(home, pool.CLAUDE) == "ana" and not any(pool.rests_until(r) for r in pool.rows(pool.CLAUDE, home))
    assert le(pool._known_file()) == {}
    troca(motor, bia)
    assert not any(pool.rows(pool.CLAUDE, x) for x in casas(claudes)) and respondem(claudes, cliente(api_key=None)) == {"claude-bia"}


def test_token_proprio_de_um_perfil_venceria_o_ajuste_e_a_troca_usa_a_fila(claudes, motor):  # noqa: F811
    pool, _ = motor
    (claudes / "profiles/beta/.env").write_text("CLAUDE_CODE_OAUTH_TOKEN=token-falso\n")
    troca(motor, chave(pool, pool.CLAUDE, claudes, "bia"))
    assert all(pool.rows(pool.CLAUDE, x) for x in casas(claudes))
    assert {escolhe(x, pool.CLAUDE) for x in casas(claudes)} == {"bia"}


def test_com_token_em_um_perfil_a_tela_nao_promete_a_conversa_aberta(claudes, motor):  # noqa: F811
    from hermes_switchboard_engine import accounts
    pool, _ = motor

    def promete():
        return next(b for b in accounts.state() if b["id"] == pool.CLAUDE)["live"]
    assert promete() is False  # há linhas na fila
    troca(motor, chave(pool, pool.CLAUDE, claudes, "bia"))
    assert promete() is True
    (claudes / "profiles/beta/.env").write_text("CLAUDE_CODE_OAUTH_TOKEN=token-falso\n")
    assert promete() is False


@pytest.mark.parametrize("fim,sugere", [(3000, False), (None, True)])
def test_o_alerta_nao_manda_para_a_conta_que_o_usuario_pos_em_descanso(claudes, motor, monkeypatch, fim, sugere):  # noqa: F811
    """O descanso com hora é escolha do usuário. O que a troca dá às outras contas não tem fim, e delas pode sugerir."""
    import time

    from hermes_switchboard_engine import accounts, limits
    pool, store = motor
    ana, bia = (chave(pool, pool.CLAUDE, claudes, x) for x in ("ana", "bia"))
    monkeypatch.setattr(limits, "read", lambda prov, key, now=False: {
        "signed_out": False, "windows": [{"label": "Current week", "used": 100 if key == ana else 10, "scope": "account",
                                          "resets": time.time() + 9000}] if key in (ana, bia) else []})
    with store.lock():
        pool.rest(pool.CLAUDE, bia, time.time() + (fim or pool.NO_END - 60))
    assert accounts.stuck()[0]["go"] == (bia if sugere else None)


@pytest.mark.parametrize("jeito", [OSError, KeyboardInterrupt])
@pytest.mark.parametrize("onde,vez", [("_set", 1), ("_set", 3), ("_drop_folders", 1), ("_drop_folders", 2), ("in_use", 2)])
def test_parada_em_cada_passo_devolve_fila_e_ajuste(claudes, motor, monkeypatch, onde, vez, jeito):  # noqa: F811
    pool, store = motor
    config = claudes / "profiles/alfa/config.yaml"
    config.write_text(config.read_text() + f"  entries:\n    {pool.CLAUDE}:\n      settings:\n"
                      f"        claude_config_dir: {claudes.parent / 'claude-ana'}\n        max_concurrent: 3\n")
    antes, bia = fotos(motor, claudes), chave(pool, pool.CLAUDE, claudes, "bia")
    original, vezes = getattr(pool, onde), []

    def para(*a):
        vezes.append(1)
        if len(vezes) == vez:
            raise jeito("disco")
        return original(*a)
    with monkeypatch.context() as m, pytest.raises((store.Refused, KeyboardInterrupt)):
        m.setattr(pool, onde, para)
        troca(motor, bia)
    if jeito is KeyboardInterrupt:
        with store.lock():
            assert pool.recover() == "recovered"
    depois = fotos(motor, claudes)
    assert [x[0] for x in depois] == [x[0] for x in antes]
    import yaml

    def sem_vazio(v):
        return {k: s for k, x in v.items() if (s := sem_vazio(x) if isinstance(x, dict) else x) != {}}
    assert [sem_vazio(yaml.safe_load(x[1])) for x in depois] == [sem_vazio(yaml.safe_load(x[1])) for x in antes]
    assert not pool.pending() and le(pool._known_file()) == {}


def test_config_ilegivel_recusa_antes_de_mudar_e_nao_esconde_as_contas(claudes, motor):  # noqa: F811
    from hermes_switchboard_engine import accounts
    pool, store = motor
    (claudes / "profiles/beta/config.yaml").write_text("model: [\n  quebrado: {")
    antes = fotos(motor, claudes)
    with pytest.raises(store.Refused) as e:
        troca(motor, chave(pool, pool.CLAUDE, claudes, "bia"))
    assert (e.value.key, e.value.values) == ("config_unreadable", {"profiles": "beta"}) and fotos(motor, claudes) == antes
    assert len(next(b for b in accounts.state() if b["id"] == pool.CLAUDE)["accounts"]) >= 2


@pytest.mark.parametrize("onde", ["_set", "_drop_folders"])
def test_perfil_apagado_no_meio_nao_volta_e_os_outros_ficam_como_estavam(claudes, motor, monkeypatch, onde):  # noqa: F811
    import shutil
    pool, store = motor
    beta, sumido = claudes / "profiles/beta", claudes / "profiles/zeta"
    shutil.copytree(beta, sumido)
    poe(sumido, "ana", pool.CLAUDE, source="manual", access_token=f"{pool.DIR_PREFIX}{claudes.parent / 'claude-ana'}")
    antes, original = fotos(motor, claudes), getattr(pool, onde)

    def apaga(*a):
        shutil.rmtree(sumido, ignore_errors=True)
        return original(*a)
    with monkeypatch.context() as m, pytest.raises(store.Refused):
        m.setattr(pool, onde, apaga)
        troca(motor, chave(pool, pool.CLAUDE, claudes, "bia"))
    assert not sumido.exists() and [x[0] for x in fotos(motor, claudes)] == [x[0] for x in antes]
    assert all(pool._setting(x) is None for x in casas(claudes)) and not pool.pending()


def test_ajuste_mudado_a_mao_no_meio_fica(claudes, motor, monkeypatch):  # noqa: F811
    pool, store = motor
    beta = claudes / "profiles/beta"

    def para(home):
        pool._set(beta, "/outra")
        raise KeyboardInterrupt
    with monkeypatch.context() as m, pytest.raises(KeyboardInterrupt):
        m.setattr(pool, "_drop_folders", para)
        troca(motor, chave(pool, pool.CLAUDE, claudes, "bia"))
    with store.lock():
        pool.recover()
    assert pool._setting(beta) == "/outra" and pool._setting(claudes) is None


def test_o_diario_nao_leva_credencial_e_a_conta_nova_do_hermes_aparece(claudes, motor, monkeypatch):  # noqa: F811
    pool, _ = motor
    visto, original = [], pool._drop_folders
    monkeypatch.setattr(pool, "_drop_folders", lambda home: (visto.append(pool._journal().read_text()), original(home)))
    troca(motor, chave(pool, pool.CLAUDE, claudes, "bia"))
    linhas = [r for b in json.loads(visto[0])["before"].values() for r in b["rows"]]
    assert linhas and all(r["access_token"].startswith(pool.DIR_PREFIX) and not r.get("refresh_token") for r in linhas)
    nova = claudes.parent / "claude-leo"
    nova.mkdir()
    poe(claudes, "leo", pool.CLAUDE, source="manual", access_token=f"{pool.DIR_PREFIX}{nova}")
    assert len(set(pool.folders(pool.owners(pool.CLAUDE)))) >= 3
    troca(motor, pool.folder_key(str(nova.resolve())))
    assert {escolhe(x, pool.CLAUDE) for x in casas(claudes)} == {"leo"} and ordem(claudes, pool.CLAUDE) == []
