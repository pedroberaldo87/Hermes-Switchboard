"""A aposta da 2.0: trocar e descansar só com a fila que o Hermes publica, sem o plugin gravar o auth.json."""
import contextlib
import os
import socket
import sys
import time
from pathlib import Path

import pytest
from conftest import CHAVE, le, par

CODEX = "openai-codex"


@pytest.fixture(autouse=True)
def sem_rede(monkeypatch):
    def nega(*a, **k):
        raise AssertionError("a prova tentou usar a rede")
    monkeypatch.setattr(socket.socket, "connect", nega)
    monkeypatch.setattr(socket, "create_connection", nega)


@contextlib.contextmanager
def perfil(home):
    from hermes_constants import reset_hermes_home_override, set_hermes_home_override
    t = set_hermes_home_override(str(home))
    try:
        yield
    finally:
        reset_hermes_home_override(t)


def fila(home, prov=CODEX):
    from agent.credential_pool import load_pool
    with perfil(home):
        return load_pool(prov)


def escolhe(home, prov=CODEX):
    from agent.credential_pool import load_pool
    with perfil(home):
        e = load_pool(prov).select()
        if e is None and prov == CHAVE and not load_pool(prov).entries():
            return login().removeprefix("claude-")
    return e.label if e else None


def login(cliente=None):
    """A pasta de login que o código real do provedor passa ao Claude Code a cada mensagem, no perfil da vez."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "directsdk"))
    import directsdk_setup as s
    env = s.apply_config_dir({"HOME": os.environ["HOME"]})
    if cliente is not None and cliente._login:
        s.apply_pool_login(env, cliente._login)
    return os.path.basename(env.get("CLAUDE_CONFIG_DIR") or ".claude")


def poe(home, nome, prov=CODEX, **campos):
    from agent.credential_pool import PooledCredential, load_pool
    dados = {"id": f"id-{nome}", "label": nome, "auth_type": "oauth", "source": "manual:device_code", "priority": 0, **campos}
    with perfil(home):
        return load_pool(prov).add_entry(PooledCredential.from_dict(prov, dados))


def descansa(home, id_, prov=CODEX, ate=None):
    from agent.credential_pool import load_pool
    with perfil(home):
        load_pool(prov).mark_exhausted_and_rotate(
            status_code=None, credential_id=id_,
            error_context={"reason": "resting", "message": "resting", "reset_at": ate or time.time() + 3650 * 86400})


def usa(home, id_, prov=CODEX):
    from agent.credential_pool import load_pool
    with perfil(home):
        p = load_pool(prov)
        p.reset_status(id_)
        assert p.move_entry(id_, 0) is not None
        for e in p.entries():
            if e.id != id_:
                descansa(home, e.id, prov)


@pytest.fixture
def duas(h):
    poe(h, "bia", **par("bia"))
    assert {e.label for e in fila(h).entries()} == {"ana", "bia"}
    return h


def test_troca_na_raiz_vale_para_o_perfil_que_herda(duas):
    beta = duas / "profiles/beta"
    assert escolhe(beta) == "ana"
    usa(duas, "id-bia")
    assert escolhe(duas) == "bia" and escolhe(beta) == "bia"
    assert not (beta / "auth.json").exists() or not (le(beta / "auth.json").get("credential_pool") or {}).get(CODEX)


def test_conta_em_descanso_nao_entra_sozinha_quando_a_outra_esgota(duas):
    from agent.credential_pool import load_pool
    usa(duas, "id-bia")
    with perfil(duas):
        p = load_pool(CODEX)
        p.select()
        assert p.mark_exhausted_and_rotate(status_code=429, credential_id="id-bia",
                                           error_context={"reset_at": time.time() + 3600}) is None
    assert escolhe(duas) is None


def test_sem_descanso_o_hermes_troca_sozinho(duas):
    """O controle: prova que é o descanso, e não outra coisa, que segura a troca automática."""
    from agent.credential_pool import load_pool
    with perfil(duas):
        p = load_pool(CODEX)
        p.select()
        p.mark_exhausted_and_rotate(status_code=429, credential_id="id-ana", error_context={"reset_at": time.time() + 3600})
    assert escolhe(duas) == "bia"


def test_descanso_com_hora_acaba_sozinho(duas):
    usa(duas, "id-bia")
    descansa(duas, "id-ana", ate=time.time() + 1.5)
    descansa(duas, "id-bia")
    assert escolhe(duas) is None
    time.sleep(2)
    assert escolhe(duas) == "ana"


def test_volta_a_conta_anterior_sem_mexer_nos_logins(duas):
    def logins():
        return {x["id"]: (x["access_token"], x["refresh_token"]) for x in le(duas / "auth.json")["credential_pool"][CODEX]}
    antes = logins()
    usa(duas, "id-bia")
    usa(duas, "id-ana")
    assert escolhe(duas) == "ana" and escolhe(duas / "profiles/beta") == "ana"
    assert logins() == antes


def test_perfil_com_copia_da_mesma_conta_e_juntado_pelo_hermes_e_segue_a_raiz(duas):
    usa(duas, "id-bia")
    assert escolhe(duas / "profiles/gama") == "bia"


def test_claude_cada_perfil_recebe_a_referencia_e_nenhum_token(h, casa):
    homes = [h, h / "profiles/alfa", h / "profiles/beta"]
    for quem in ("ana", "bia"):
        pasta = casa / f"claude-{quem}"
        pasta.mkdir()
        for home in homes:
            poe(home, quem, CHAVE, source="manual", access_token=f"claude-config-dir:{pasta}")
    for home in homes:
        usa(home, "id-bia", CHAVE)
        assert escolhe(home, CHAVE) == "bia"
