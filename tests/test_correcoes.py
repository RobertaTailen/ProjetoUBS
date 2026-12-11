"""Achados médios e baixos da Fase 01 (AU-07, 13, 14, 15, 17, 18, 20, 21, 22, 23)."""
from datetime import timedelta

import pytest

from app import auth, db
from app.main import app
from tests.test_api import agenda, agendar, cli, login, paciente, profissional, rel, responder  # noqa: F401

PERIODO = "inicio=2027-01-01&fim=2027-01-31"


@pytest.fixture
def consulta(cli):
    vagas = agenda(cli, profissional(cli))
    return agendar(cli, vagas[0]["id"], paciente(cli)).json()


def semear(cli):
    assert cli.post("/api/v1/demo/seed").status_code == 200


def sql(consulta_sql, *args):
    con = db.conectar()
    try:
        return [tuple(r) for r in con.execute(consulta_sql, args)]
    finally:
        con.close()


def perfil(nome):
    return {"Authorization": "Bearer " + auth.emitir_token(nome, nome)[0]}


def test_au07_tokens_do_seed_nao_sao_previsiveis(cli):
    semear(cli)
    tokens = [t for (t,) in sql("SELECT token FROM consultas")]
    assert all(len(t) >= 20 for t in tokens) and len(set(tokens)) == len(tokens)


def test_au13_acs_ve_somente_a_propria_microarea(cli):
    semear(cli)
    todas = cli.get(f"/api/v1/faltosos?{PERIODO.replace('2027-01-01', '2026-12-01')}").json()
    minhas = cli.get(f"/api/v1/faltosos?{PERIODO.replace('2027-01-01', '2026-12-01')}", headers=perfil("acs")).json()
    assert len(todas) > 1 and [g["microarea"] for g in minhas] == ["Bairro de Fátima"]


def test_au13_acs_sem_vinculo_nao_ve_ninguem(cli):
    assert cli.get(f"/api/v1/faltosos?{PERIODO}", headers=perfil("acs")).json() == []


def test_au14_leitura_de_cadastro_fica_registrada_sem_o_termo(cli):
    p = paciente(cli)
    cli.get("/api/v1/pacientes?busca=Paciente Teste")
    cli.get(f"/api/v1/pacientes/{p}")
    cli.get(f"/fhir/Patient/{p}")
    leituras = [a for a in cli.get("/api/v1/auditoria").json() if a["acao"] == "LER_CADASTRO"]
    assert len(leituras) == 3 and all(a["ator"] == "gerente:gerente" for a in leituras)
    assert not any("Paciente Teste" in (a["detalhe"] or "") for a in leituras)


@pytest.mark.parametrize("como", ["cancelar", "presenca"])
def test_au15_encerrar_a_consulta_encerra_as_tarefas(cli, rel, consulta, como):
    responder(cli, "preciso levar algum exame?")
    if como == "cancelar":
        assert cli.post(f"/api/v1/consultas/{consulta['id']}/cancelamento").status_code == 200
    else:
        rel.agora = rel.agora.replace(day=14, hour=9)
        r = cli.post(f"/api/v1/consultas/{consulta['id']}/presenca", json={"compareceu": True})
        assert r.status_code == 200, r.text
    assert cli.get("/api/v1/tarefas").json() == []


def test_au15_confirmar_nao_apaga_tarefa_urgente(cli, consulta):
    responder(cli, "estou passando mal")
    assert responder(cli, "vou comparecer")["acao"] == "CONFIRMOU"
    assert [t["tipo"] for t in cli.get("/api/v1/tarefas").json()] == ["URGENTE"]


def test_au17_equipe_nao_cancela_consulta_passada(cli, rel, consulta):
    rel.agora += timedelta(days=10)
    r = cli.post(f"/api/v1/consultas/{consulta['id']}/cancelamento")
    assert r.status_code == 422 and r.json()["type"] == "/problemas/consulta-passada"
    assert cli.get(f"/api/v1/consultas/{consulta['id']}").json()["status"] == "AGENDADA"


@pytest.mark.parametrize("rota", ["/api/v1/pacientes?limit=-1", "/api/v1/auditoria?limit=-1",
                                  "/api/v1/pacientes?limit=0",
                                  "/api/v1/indicadores?inicio=2027-02-30&fim=2027-03-01",
                                  "/api/v1/faltosos?inicio=2027-13-01&fim=2027-12-31"])
def test_au20_au21_parametros_invalidos(cli, rota):
    assert cli.get(rota).status_code == 422


@pytest.mark.parametrize("corpo", [{"nome": "    ", "cns": "700000000000009"},
                                   {"nome": "Pessoa Sintética", "cpf": "00000000000"},
                                   {"nome": "Pessoa Sintética", "cns": "111111111111111"}])
def test_au21_cadastro_com_conteudo_invalido(cli, corpo):
    assert cli.post("/api/v1/pacientes", json={"telefone": "11999990009", **corpo}).status_code == 422


def test_au22_request_id_limitado_e_log_sem_token(cli, consulta, caplog):
    assert cli.get("/api/v1/profissionais", headers={"X-Request-ID": "abc-123"}).headers["x-request-id"] == "abc-123"
    for ruim in ("a" * 5000, "<script>"):
        assert len(cli.get("/api/v1/profissionais", headers={"X-Request-ID": ruim}).headers["x-request-id"]) == 32
    with caplog.at_level("INFO", logger="agendaubs"):
        cli.get(f"/api/v1/confirmacoes/{consulta['token']}")
    texto = " ".join(r.getMessage() for r in caplog.records if r.name == "agendaubs")
    assert "/confirmacoes/{token}" in texto and consulta["token"] not in texto


def test_au23_cabecalhos_de_protecao(cli):
    h = cli.get("/").headers
    assert h["x-content-type-options"] == "nosniff" and h["x-frame-options"] == "DENY"
    assert h["referrer-policy"] == "no-referrer" and "frame-ancestors 'none'" in h["content-security-policy"]
    assert "content-security-policy" not in cli.get("/docs").headers       # o Swagger usa CDN


def test_au18_contrato_documenta_seguranca_e_erros():
    doc = app.openapi()
    assert doc["components"]["securitySchemes"]["bearerAuth"]["scheme"] == "bearer"
    agendar_op = doc["paths"]["/api/v1/consultas"]["post"]
    assert agendar_op["security"] == [{"bearerAuth": []}]
    for codigo in ("401", "403", "409", "503"):
        assert "application/problem+json" in agendar_op["responses"][codigo]["content"]
    assert "security" not in doc["paths"]["/api/v1/auth/login"]["post"]
    assert "404" in doc["paths"]["/api/v1/consultas/{consulta_id}"]["get"]["responses"]


def test_au13_base_de_demonstracao_antiga_recebe_o_vinculo_do_acs_ao_iniciar(cli):
    """Base carregada antes de existir o vínculo: sem isto a busca ativa do ACS ficaria vazia."""
    semear(cli)
    con = db.conectar()
    with con:
        con.execute("DELETE FROM acs_microareas")
    con.close()
    db.inicializar()
    assert sql("SELECT login, microarea FROM acs_microareas") == [("acs", "Bairro de Fátima")]
