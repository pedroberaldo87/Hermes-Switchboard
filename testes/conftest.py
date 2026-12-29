"""Casa falsa, contas falsas. O código do Hermes e do DirectSDK é o real; provedor nenhum é chamado."""
import base64
import importlib
import importlib.util
import json
import os
import stat
import sys
import time
from pathlib import Path

import pytest

AQUI = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AQUI / "nucleo-hermes"))
PERFIS = ("alfa", "beta", "gama")
CHAVE = "claude-subscription-directsdk-experimental"


def carrega_motor():
    """O motor pelo nome que o plugin usa. A rota, ao ser carregada, põe a cópia dela no lugar desta."""
    pasta = AQUI / "plugin/dashboard/engine"
    spec = importlib.util.spec_from_file_location("hermes_switchboard_engine", pasta / "__init__.py",
                                                  submodule_search_locations=[str(pasta)])
    sys.modules[spec.name] = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sys.modules[spec.name])


carrega_motor()

FALSO_CLAUDE = r'''#!@PY@
import json, os, sys, pathlib
d = os.environ.get("CLAUDE_CONFIG_DIR")
arq = pathlib.Path(d) / ".claude.json" if d else pathlib.Path(os.environ["HOME"]) / ".claude.json"
def le():
    try: return json.loads(arq.read_text())
    except OSError: return {}
if any(k in os.environ for k in ("CLAUDE_CODE_OAUTH_TOKEN", "ANTHROPIC_API_KEY", "TELEGRAM_BOT_TOKEN")): sys.exit("token herdado")
if os.name == "posix":
    import pwd
    if not os.environ.get("USER") == os.environ.get("LOGNAME") == pwd.getpwuid(os.getuid()).pw_name: sys.exit("identidade incorreta")
acao = sys.argv[1:3]
if acao == ["auth", "status"]:
    c = le(); ok = bool(c.get("oauthAccount")) and not c.get("caiu")
    quem = {"email": c["oauthAccount"].get("emailAddress")} if ok else {}
    print(json.dumps({"loggedIn": ok, "authMethod": "claude.ai" if ok else "none", **quem})); sys.exit(0 if ok else 1)
if acao == ["auth", "login"]:
    print("Opening browser to sign in\u2026\nIf the browser didn't open, visit:\nhttps://claude.example/oauth?code=true")
    print("Paste code here if prompted > ", end="", flush=True)
    (pathlib.Path(os.environ["HOME"]) / "navegador").write_text(os.environ.get("BROWSER", "SEM"))
    cod = sys.stdin.readline().strip()
    if not cod.startswith("ok-"): print("Couldn't log in: That code wasn't accepted."); sys.exit(1)
    arq.write_text(json.dumps({"oauthAccount": {"accountUuid": cod[3:], "emailAddress": cod[3:] + "@falso.test"}}))
    sys.exit(0)
if acao == ["auth", "logout"]:
    arq.unlink(missing_ok=True)
    (pathlib.Path(os.environ["HOME"]) / "logouts").open("a").write((d or "PADRAO") + "\n"); sys.exit(0)
sys.exit(2)
'''


def jwt(quem, serie=0, vale=864000):
    def b(x):
        return base64.urlsafe_b64encode(json.dumps(x).encode()).rstrip(b"=").decode()
    corpo = {"exp": int(time.time() + vale), "sub": quem, "serie": serie, "email": f"{quem}@falso.test",
             "https://api.openai.com/auth": {"chatgpt_account_id": f"org-{quem}", "chatgpt_user_id": f"user-{quem}"}}
    return f"{b({'alg': 'none'})}.{b(corpo)}.x"


def par(quem, serie=0, vale=864000):
    return {"access_token": jwt(quem, serie, vale), "refresh_token": f"rt-{quem}-{serie}"}


def store(quem=None, extra_fila=()):
    d = {"version": 1, "providers": {}, "credential_pool": {"nous": [{"id": "n1", "source": "manual", "access_token": "x"}]}}
    if quem:
        p = par(quem)
        d["providers"]["openai-codex"] = {"tokens": p, "last_refresh": "2026-12-01T00:00:00Z", "auth_mode": "chatgpt"}
        d["credential_pool"]["openai-codex"] = [
            {"id": f"id-{quem}", "label": quem, "auth_type": "oauth", "source": "device_code", "priority": 0,
             "base_url": "https://chatgpt.com/backend-api/codex", "last_refresh": "2026-12-01T00:00:00Z", **p}]
    if extra_fila:
        d["credential_pool"].setdefault("openai-codex", []).extend(extra_fila)
    return d


def FalsoClaude():
    """Lê o limite como o provedor real: pasta sem ninguém logado responde com o motivo, em palavras."""
    from datetime import UTC, datetime

    from providers.base import ProviderProfile

    class Falso(ProviderProfile):
        def fetch_account_usage(self, *, base_url=None, api_key=None):
            from agent.account_usage import AccountUsageSnapshot, AccountUsageWindow
            pasta = str(api_key or "").removeprefix("claude-config-dir:")
            dono = Path(os.environ["HOME"]) if Path(pasta).name == ".claude" else Path(pasta)
            ok = (dono / ".claude.json").is_file()
            return AccountUsageSnapshot(
                provider=CHAVE, source="falso", fetched_at=datetime.now(UTC),
                windows=(AccountUsageWindow(label="Current week", used_percent=10.0),) if ok else (),
                unavailable_reason=None if ok else "no Claude subscription login found (run `claude` and log in)")
    return Falso


@pytest.fixture
def casa(tmp_path, monkeypatch):
    """HOME falso com a raiz e três perfis; "gama" tem login OpenAI próprio, como na instalação real."""
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    h = tmp_path / "hermes"  # fora de ~/.hermes: o Hermes recusa tocar no arquivo real durante testes
    monkeypatch.setenv("HERMES_HOME", str(h))
    for k in ("CLAUDE_CONFIG_DIR", "CLAUDE_CODE_OAUTH_TOKEN", "ANTHROPIC_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    for home in [h, *(h / "profiles" / p for p in PERFIS)]:
        home.mkdir(parents=True)
        (home / "config.yaml").write_text(
            f"# comentário do usuário\nmodel:\n  provider: {CHAVE}\n  default: claude-opus\nplugins:\n  enabled: [{CHAVE}]\n")
        (home / "SOUL.md").write_text("x")
        (home / ".env").write_text("OUTRA=1\n")
    (h / "auth.json").write_text(json.dumps(store("ana")))
    (h / "profiles/gama/auth.json").write_text(json.dumps(store("ana")))
    (h / "profiles/alfa/auth.json").write_text(json.dumps(store()))
    # Como na instalação real: o provedor do Claude Code é de processo externo, com uma fila por perfil.
    from providers import get_provider_profile, register_provider
    if get_provider_profile(CHAVE) is None:
        register_provider(FalsoClaude()(name=CHAVE, auth_type="external_process"))
    b = tmp_path / ".local/bin"
    b.mkdir(parents=True)
    (b / "claude").write_text(FALSO_CLAUDE.replace("@PY@", sys.executable))
    (b / "claude").chmod(0o755)
    monkeypatch.setenv("PATH", f"{b}:/usr/bin:/bin")
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".claude.json").write_text(json.dumps({"oauthAccount": {"accountUuid": "ana", "emailAddress": "ana@falso.test"}}))
    return tmp_path


class Api:
    """O plugin_api.py carregado como o Hermes carrega, atendido por HTTP."""

    def __init__(self):
        from fastapi import FastAPI
        from fastapi.testclient import TestClient
        spec = importlib.util.spec_from_file_location("hermes_dashboard_plugin_teste", AQUI / "plugin/dashboard/plugin_api.py")
        self.mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.mod)
        app = FastAPI()
        app.include_router(self.mod.router, prefix="/api/plugins/hermes-switchboard")
        self.http = TestClient(app)

    def get(self, c):
        r = self.http.get("/api/plugins/hermes-switchboard" + c)
        assert r.status_code == 200, r.text
        self.sem_token(r.text)
        return r.json()

    def post(self, c, corpo):
        r = self.http.post("/api/plugins/hermes-switchboard" + c, json=corpo)
        assert r.status_code == 200, r.text
        self.sem_token(r.text)
        return r.json()

    @staticmethod
    def sem_token(texto):
        assert "rt-" not in texto and "eyJ" not in texto and "access_token" not in texto


@pytest.fixture
def api(casa):
    return Api()


@pytest.fixture
def h(casa):
    return casa / "hermes"


def le(p):
    return json.loads(Path(p).read_text())


def modo(p):
    return stat.S_IMODE(os.stat(p).st_mode)


# Ataques das auditorias que descrevem escolhas, e não defeitos. Se um dia passarem, a rodada avisa.
TODAS_NO_LIMITE = "com todas as contas no limite o Hermes não escolhe nenhuma; a tela mostra a primeira que volta"
SO_MORTA = "perfil só com conta deslogada: a tela a mostra como a dele, e por isso o descanso dela é recusado; nada muda sozinho"
ACEITOS = {
    "test_17_login_novo_entra_descansando_e_nao_troca_a_em_uso":
        "o ataque passa a conta nova por variável de ambiente, e desde a 0.1.2 o login não herda o ambiente",
    "test_208_live_com_token_no_perfil_promete_o_que_nao_cumpre":
        "corrigido: com token em um perfil a tela já não promete; o teste começa exigindo a promessa antiga. A prova do"
        " comportamento está em test_auditoria_209.py, e a do aviso em test_conversa_aberta.py",
    "test_207_askLive_a_conversa_aberta_com_linha_segue_a_conta_antiga":
        "conversa aberta sobre uma linha da fila: o Hermes a prende nela, e a tela manda abrir outra; sem linha, ela segue"
        " a troca (test_conversa_aberta_segue_cada_troca)",
    "test_207_askLive_b_conversa_sem_fila_segue_a_pasta_da_configuracao":
        "a conversa já segue a troca; o teste procura a pasta em hermes/claude-bia, e a fixture a cria um nível acima",
    "test_206_descanso_de_conta_viva_na_raiz_com_linha_morta_no_perfil": SO_MORTA,
    "test_205_e_descanso_da_troca_some_quando_o_perfil_com_copia_mais_nova_carrega":
        "o próprio Hermes limpa o descanso da raiz ao adotar um token mais novo; a conta escolhida segue em primeiro",
    "test_204_b_fila_aleatoria_tela_igual_ao_select_do_runtime[openai-codex]": TODAS_NO_LIMITE,
    f"test_204_b_fila_aleatoria_tela_igual_ao_select_do_runtime[{CHAVE}]": TODAS_NO_LIMITE,
    "test_204_c_entitlement_gravado_ha_200_dias_volta_com_validade_de_hoje":
        "modelo fora do plano: o Hermes conta 365 dias sempre que grava, e o plugin só grava por ele",
    "test_204_e_copia_morta_unica_do_perfil_de_fora_e_contada_em_uso":
        "perfil só com contas deslogadas: a tela mostra a primeira, como deslogada, em vez de nenhuma",
    "test_204_e_copia_morta_do_perfil_de_fora_nao_tem_o_texto_de_morta":
        "o perfil fica com o login só dele (leo), e é isso que o texto diz",
    "test_204_f_linha_morta_na_raiz_e_viva_em_outro_perfil_tela_nao_diz_deslogada":
        "a conta da raiz está deslogada mesmo, e a troca a recusa; a tela diz o mesmo",
    "test_203_c_troca_preserva_pausa_por_modelo_da_conta_de_destino":
        "quem escolhe a conta quer usá-la já; com as outras em descanso, manter a pausa deixaria o perfil sem conta",
    "test_203_c_troca_com_sucesso_para_conta_em_limite_mantem_o_castigo": "a mesma escolha, para o limite da conta inteira",
    "test_203_c_tela_igual_a_escolha_do_runtime_para_o_modelo_do_perfil":
        "pede uma resposta só para dois modelos; o caso certo é test_a_conta_em_uso_segue_o_modelo_de_cada_perfil",
    "test_203_b_sonda_copia_morta_device_code_o_hermes_ressuscita_ao_carregar":
        "sonda do auditor: mostra o Hermes apagando a linha, e não o plugin",
    "test_11_desfazer_devolve_ordem_e_castigo_de_cada_tipo[pausa_vencida]":
        "pausa que já acabou some do registro; a conta segue livre",
    "test_16_login_nao_aceita_palavra_comum_como_codigo":
        "o Hermes só escreve depois de 'code:' o código do provedor, que pode ser só letras",
    "test_01_tela_igual_ao_que_o_hermes_usa[negativo]":
        "única conta, deslogada há mais de um dia: o Hermes a apaga ao usar; a tela a mostra como deslogada até lá",
}


# Provas da troca pela fila no Claude. Ela segue valendo quando um perfil tem token próprio (ou com a troca sozinha
# ligada), e é nessa condição que rodam. A troca pelo ajuste tem as dela em test_conversa_aberta.py.
PELA_FILA = {
    "test_01_queda_no_meio_volta_inteira", "test_02_disco_cheio_no_meio_volta_inteira",
    "test_04_diario_ilegivel_nao_some_com_a_metade_trocada", "test_07_perfil_removido_no_meio_nao_deixa_metade",
    "test_10_outras_contas_descansam_e_auto_as_libera", "test_11_desfazer_restaura_ordem_e_descanso_exatos",
    "test_04_before_que_nao_se_desfaz_nao_trava_a_troca_para_sempre", "test_05_desfazer_devolve_castigo_de_401_sem_hora",
    *(f"test_06_queda_em_cada_ponto_da_troca_volta_ou_fica_inteira[troca{n}]" for n in range(1, 5)),
    *(f"test_falha_no_meio_devolve_todos[{n}]" for n in range(1, 4)), "test_queda_no_meio_volta_na_proxima_abertura",
    "test_um_diario_estragado_e_a_copia_desfaz_a_troca[_journal]",
    "test_um_diario_estragado_e_a_copia_desfaz_a_troca[_journal_copy]",
}


@pytest.fixture(autouse=True)
def motor_novo_a_cada_teste():
    """As cópias do plugin dividem o motor no processo; entre um teste e outro ele não pode sobrar."""
    sys.modules.pop("hermes_switchboard_plugin_api", None)


@pytest.fixture(autouse=True)
def perfil_com_token(request, monkeypatch):
    if request.node.name in PELA_FILA:
        from agent import secret_scope
        original = secret_scope.build_profile_secret_scope
        monkeypatch.setattr(secret_scope, "build_profile_secret_scope",
                            lambda *a, **k: {**original(*a, **k), "CLAUDE_CODE_OAUTH_TOKEN": "falso"})


def pytest_collection_modifyitems(items):
    for i in items:
        if i.name in ACEITOS:
            i.add_marker(pytest.mark.xfail(reason=ACEITOS[i.name], strict=True))
