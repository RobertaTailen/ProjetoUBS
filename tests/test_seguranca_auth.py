"""AU-04, AU-05, AU-06, AU-08 e AU-09: autenticação."""
import base64
import hashlib
import hmac
import json
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app import auth, db
from app.main import app
from tests.test_api import cli, rel  # noqa: F401

FORTE = "segredo-sintetico-de-teste-com-mais-de-32-caracteres"
LOGIN = "/api/v1/auth/login"


def entrar(c, login, senha):
    return c.post(LOGIN, json={"login": login, "senha": senha}, headers={"Authorization": ""})


def forjar(segredo, perfil="gerente", exp=None):
    corpo = base64.urlsafe_b64encode(json.dumps(
        {"sub": "gerente", "perfil": perfil, "exp": exp or int(time.time()) + 3600}).encode()).rstrip(b"=").decode()
    assinatura = base64.urlsafe_b64encode(hmac.new(segredo.encode(), corpo.encode(), hashlib.sha256).digest())
    return {"Authorization": f"Bearer {corpo}.{assinatura.rstrip(b'=').decode()}"}


# ---------------------------------------------------------------- AU-05 segredo

@pytest.mark.parametrize("segredo", ["dev-apenas-troque-em-producao", "troque-este-segredo"])
def test_au05_segredos_publicados_nao_forjam_acesso(cli, monkeypatch, segredo):
    monkeypatch.delenv("AGENDAUBS_SECRET", raising=False)
    assert cli.get("/api/v1/auditoria", headers=forjar(segredo)).status_code == 401


def test_au05_token_adulterado_expirado_ou_malformado(cli, monkeypatch):
    monkeypatch.setenv("AGENDAUBS_SECRET", FORTE)
    token = auth.emitir_token("recepcao", "recepcao")[0]
    corpo, assinatura = token.split(".")
    outro_corpo = forjar("x", "gerente")["Authorization"].split()[1].split(".")[0]
    ruins = [f"{outro_corpo}.{assinatura}", f"{corpo}.{assinatura[:-2]}AA", corpo, "a.b.c", "...",
             auth.emitir_token("gerente", "gerente", agora=time.time() - 9 * 3600)[0]]
    for t in ruins:
        assert cli.get("/api/v1/auditoria", headers={"Authorization": f"Bearer {t}"}).status_code == 401, t
    assert cli.get("/api/v1/auditoria", headers=forjar(FORTE)).status_code == 200


@pytest.mark.parametrize("segredo", [None, "curto", "dev-apenas-troque-em-producao", "troque-este-segredo"])
def test_au05_fora_da_demonstracao_exige_segredo_forte(tmp_path, monkeypatch, segredo):
    monkeypatch.setenv("AGENDAUBS_DB", str(tmp_path / "p.db"))
    monkeypatch.setenv("AGENDAUBS_DEMO", "0")
    if segredo is None:
        monkeypatch.delenv("AGENDAUBS_SECRET", raising=False)
    else:
        monkeypatch.setenv("AGENDAUBS_SECRET", segredo)
    with pytest.raises(RuntimeError):
        with TestClient(app):
            pass


# ---------------------------------------------------------------- AU-06 contas de demonstração

def test_au06_sem_configuracao_explicita_nao_ha_demonstracao(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENDAUBS_DB", str(tmp_path / "p.db"))
    monkeypatch.delenv("AGENDAUBS_DEMO", raising=False)
    monkeypatch.setenv("AGENDAUBS_SECRET", FORTE)
    with TestClient(app) as c:
        assert entrar(c, "gerente", "gerente123").status_code == 401
        assert c.post("/api/v1/demo/seed", headers=forjar(FORTE)).status_code == 403
    con = db.conectar()
    assert con.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0] == 0
    assert con.execute("SELECT COUNT(*) FROM pacientes").fetchone()[0] == 0
    con.close()


def test_au06_banco_da_demonstracao_reaproveitado_nao_aceita_senhas_conhecidas(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENDAUBS_DB", str(tmp_path / "p.db"))
    monkeypatch.setenv("AGENDAUBS_DEMO", "1")
    monkeypatch.setenv("AGENDAUBS_AUTO_SEED", "1")
    monkeypatch.setenv("AGENDAUBS_SECRET", FORTE)
    with TestClient(app) as c:
        assert entrar(c, "gerente", "gerente123").status_code == 200
    con = db.conectar()
    with con:
        h, sal = auth.hash_senha("senha-propria-forte")
        con.execute("INSERT INTO usuarios (login,nome,perfil,senha_hash,sal) VALUES ('ubs.gestao','G','gerente',?,?)",
                    (h, sal))
    con.close()
    monkeypatch.setenv("AGENDAUBS_DEMO", "0")
    with TestClient(app) as c:
        for login in ("gerente", "recepcao", "acs", "integracao", "paciente", "paciente2", "profissional"):
            assert entrar(c, login, login + "123").status_code == 401, login
        assert entrar(c, "ubs.gestao", "senha-propria-forte").status_code == 200


def test_au08_carga_de_teste_exige_gerente(cli):
    assert cli.post("/api/v1/demo/seed", headers={"Authorization": ""}).status_code == 401
    recepcao = {"Authorization": "Bearer " + auth.emitir_token("recepcao", "recepcao")[0]}
    assert cli.post("/api/v1/demo/seed", headers=recepcao).status_code == 403


# ---------------------------------------------------------------- AU-09 tentativas de senha

def test_au09_cinco_erros_bloqueiam_por_15_minutos(cli, rel):
    assert [entrar(cli, "recepcao", "errada-1").status_code for _ in range(5)] == [401] * 5
    r = entrar(cli, "recepcao", "recepcao123")
    assert r.status_code == 429 and int(r.headers["retry-after"]) > 0
    assert r.headers["content-type"].startswith("application/problem+json")
    assert entrar(cli, "gerente", "gerente123").status_code == 200      # outra conta não é afetada
    rel.agora += timedelta(minutes=16)
    assert entrar(cli, "recepcao", "recepcao123").status_code == 200


def test_au09_tentativas_em_paralelo_nao_burlam_o_limite(cli):
    with ThreadPoolExecutor(20) as pool:
        codigos = list(pool.map(lambda n: entrar(cli, "acs", f"errada-{n}").status_code, range(20)))
    assert codigos.count(401) <= 5 and set(codigos) <= {401, 429}
