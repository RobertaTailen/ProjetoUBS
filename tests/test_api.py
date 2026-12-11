"""Testes de API e de regras. Cada teste cita o requisito que verifica (matriz de rastreabilidade)."""
import sqlite3
from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from app import db, regras as R
from app.main import app, relogio

SEG = datetime(2027, 1, 11, 8, 0)  # segunda-feira, 08:00


class Relogio:
    def __init__(self):
        self.agora = SEG


@pytest.fixture
def rel():
    return Relogio()


@pytest.fixture
def cli(tmp_path, monkeypatch, rel):
    monkeypatch.setenv("AGENDAUBS_DB", str(tmp_path / "teste.db"))
    monkeypatch.setenv("AGENDAUBS_AUTO_SEED", "0")
    app.dependency_overrides[relogio] = lambda: rel.agora
    with TestClient(app) as c:
        c.headers["Authorization"] = "Bearer " + login(c, "gerente")
        yield c
    app.dependency_overrides.clear()


def login(c, quem):
    r = c.post("/api/v1/auth/login", json={"login": quem, "senha": quem + "123"})
    assert r.status_code == 200, r.text
    return r.json()["token"]


# ---------------------------------------------------------------- auxiliares

def paciente(cli, n=1, micro="01", canal="whatsapp"):
    r = cli.post("/api/v1/pacientes", json={"cns": f"70000000000000{n}", "nome": f"Paciente Teste {n}",
                                            "telefone": f"119999900{n:02d}", "canal": canal, "microarea": micro})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def profissional(cli, tipo="medico"):
    return cli.post("/api/v1/profissionais", json={"nome": f"Prof {tipo}", "tipo": tipo}).json()["id"]


def agenda(cli, prof, data="2027-01-14", ini="08:00", fim="09:00", dur=20):
    r = cli.post("/api/v1/agendas", json={"profissional_id": prof, "data": data, "inicio": ini, "fim": fim,
                                          "duracao_min": dur})
    assert r.status_code == 201, r.text
    return cli.get(f"/api/v1/vagas?data={data}").json()


def agendar(cli, vaga, pac, **headers):
    return cli.post("/api/v1/consultas", json={"vaga_id": vaga, "paciente_id": pac}, headers=headers)


# ---------------------------------------------------------------- cadastros e agenda

def test_ct001_cadastro_paciente_e_duplicado(cli):  # RF-001
    paciente(cli)
    r = cli.post("/api/v1/pacientes", json={"cns": "700000000000001", "nome": "Outro Nome", "telefone": "11999990000"})
    assert r.status_code == 409
    assert r.headers["content-type"].startswith("application/problem+json")  # RNF-INT-01
    assert r.json()["type"] == "/problemas/paciente-duplicado"


def test_ct001b_exige_cns_ou_cpf(cli):  # RF-001
    r = cli.post("/api/v1/pacientes", json={"nome": "Sem Documento", "telefone": "11999990000"})
    assert r.status_code == 422
    assert "CNS ou CPF" in r.json()["detail"]


def test_ct001c_cadastro_aceita_nome_completo_do_bairro(cli):
    r = cli.post("/api/v1/pacientes", json={
        "cns": "700000000000099", "nome": "Paciente Região Teste", "telefone": "11999990099",
        "microarea": "Sagrada Família",
    })
    assert r.status_code == 201, r.text
    assert r.json()["microarea"] == "Sagrada Família"


def test_ct002_abrir_agenda_gera_vagas(cli):  # RF-002
    vagas = agenda(cli, profissional(cli), ini="08:00", fim="10:00", dur=20)
    assert len(vagas) == 6
    assert vagas[0]["inicio"] == "2027-01-14T08:00:00" and vagas[-1]["fim"] == "2027-01-14T10:00:00"


def test_ct003_lista_so_vagas_livres_por_tipo(cli):  # RF-003
    med, enf = profissional(cli, "medico"), profissional(cli, "enfermeiro")
    vagas = agenda(cli, med)
    agenda(cli, enf)
    agendar(cli, vagas[0]["id"], paciente(cli))
    livres_med = cli.get("/api/v1/vagas?data=2027-01-14&tipo=medico").json()
    assert len(livres_med) == 2 and all(v["tipo"] == "medico" for v in livres_med)


# ---------------------------------------------------------------- agendamento

def test_ct010_agendar_e_vaga_ocupada(cli):  # RF-010, RN-01
    vagas = agenda(cli, profissional(cli))
    r = agendar(cli, vagas[0]["id"], paciente(cli, 1))
    assert r.status_code == 201 and r.json()["status"] == "AGENDADA"
    assert r.headers["Location"].endswith(f"/consultas/{r.json()['id']}")
    r2 = agendar(cli, vagas[0]["id"], paciente(cli, 2))
    assert r2.status_code == 409 and r2.json()["type"] == "/problemas/vaga-ocupada"


def test_ct010b_indice_unico_protege_rn01_no_banco(cli, tmp_path):  # RN-01 (defesa em profundidade)
    vagas = agenda(cli, profissional(cli))
    p1, p2 = paciente(cli, 1), paciente(cli, 2)
    agendar(cli, vagas[0]["id"], p1)
    con = db.conectar(str(tmp_path / "teste.db"))
    with pytest.raises(sqlite3.IntegrityError):
        con.execute("INSERT INTO consultas (vaga_id, paciente_id, status, canal_origem, token, criada_em) "
                    "VALUES (?, ?, 'AGENDADA', 'recepcao', 'x', '2027-01-11T08:00:00')", (vagas[0]["id"], p2))
    con.close()


def test_ct011_idempotencia(cli):  # RNF-INT-02
    vagas = agenda(cli, profissional(cli))
    pac = paciente(cli)
    r1 = agendar(cli, vagas[0]["id"], pac, **{"Idempotency-Key": "abc-123"})
    r2 = agendar(cli, vagas[0]["id"], pac, **{"Idempotency-Key": "abc-123"})
    assert r1.status_code == 201 and r2.status_code == 200
    assert r1.json()["id"] == r2.json()["id"]


def test_ct012_duplicada_no_mesmo_dia(cli):  # RF-011, RN-02
    vagas = agenda(cli, profissional(cli))
    pac = paciente(cli)
    agendar(cli, vagas[0]["id"], pac)
    r = agendar(cli, vagas[1]["id"], pac)
    assert r.status_code == 409 and r.json()["type"] == "/problemas/consulta-duplicada-no-dia"


def test_ct013_vaga_no_passado(cli, rel):  # RN-03
    vagas = agenda(cli, profissional(cli))
    rel.agora = datetime(2027, 1, 14, 9, 0)
    assert agendar(cli, vagas[0]["id"], paciente(cli)).status_code == 422


# ---------------------------------------------------------------- lembretes e confirmação

def test_ct020_lembretes_48h_e_24h_sem_dado_clinico(cli, rel):  # RF-020, RN-04, RNF-PRIV-01
    vagas = agenda(cli, profissional(cli))  # quinta 08:00
    c = agendar(cli, vagas[0]["id"], paciente(cli)).json()
    lembs = cli.get(f"/api/v1/lembretes?consulta_id={c['id']}").json()
    assert [(l["tipo"], l["programado_para"]) for l in lembs] == [
        ("48h", "2027-01-12T08:00:00"), ("24h", "2027-01-13T08:00:00")]

    assert cli.post("/api/v1/jobs/lembretes").json()["enviados"] == []  # nada venceu ainda
    rel.agora = datetime(2027, 1, 12, 8, 1)
    env = cli.post("/api/v1/jobs/lembretes").json()["enviados"]
    assert len(env) == 1 and env[0]["tipo"] == "48h"
    msg = env[0]["mensagem"]
    assert msg.startswith("Olá, Paciente!") and "14/01 às 08:00" in msg and f"#confirmar/{c['token']}" in msg
    assert "medico" not in msg.lower() and "Teste" not in msg  # só primeiro nome, sem tipo de atendimento
    assert env[0]["telefone"] == "(11) *****-0001"
    assert cli.post("/api/v1/jobs/lembretes").json()["enviados"] == []  # não reenvia


def test_ct021_so_lembretes_que_cabem_no_prazo(cli, rel):  # RN-04
    vagas = agenda(cli, profissional(cli))
    rel.agora = datetime(2027, 1, 13, 0, 0)  # 32h antes: só o de 24h
    c = agendar(cli, vagas[0]["id"], paciente(cli)).json()
    assert [l["tipo"] for l in cli.get(f"/api/v1/lembretes?consulta_id={c['id']}").json()] == ["24h"]


def test_ct022_confirmar_pelo_link(cli):  # RF-021
    vagas = agenda(cli, profissional(cli))
    c = agendar(cli, vagas[0]["id"], paciente(cli)).json()
    assert cli.get(f"/api/v1/confirmacoes/{c['token']}").json()["paciente"] == "Paciente"
    r = cli.post(f"/api/v1/confirmacoes/{c['token']}", json={"acao": "confirmar"})
    assert r.json()["status"] == "CONFIRMADA"
    assert cli.post(f"/api/v1/confirmacoes/{c['token']}", json={"acao": "confirmar"}).status_code == 200
    assert cli.post("/api/v1/confirmacoes/token-falso", json={"acao": "confirmar"}).status_code == 404


def test_ct023_pendente_confirmacao(cli, rel):
    vagas = agenda(cli, profissional(cli))
    p1, p2 = paciente(cli, 1), paciente(cli, 2)
    c1 = agendar(cli, vagas[0]["id"], p1).json()
    c2 = agendar(cli, vagas[1]["id"], p2).json()
    cli.post(f"/api/v1/confirmacoes/{c2['token']}", json={"acao": "confirmar"})
    rel.agora = datetime(2027, 1, 13, 21, 0)  # 11h antes
    pend = cli.get("/api/v1/consultas?data=2027-01-14&pendentes=true").json()
    assert [p["id"] for p in pend] == [c1["id"]]


# ---------------------------------------------------------------- cancelamento e lista de espera

def _cenario_lista(cli):
    vagas = agenda(cli, profissional(cli))
    dono = paciente(cli, 1)
    c = agendar(cli, vagas[0]["id"], dono).json()
    a, b, d = paciente(cli, 2), paciente(cli, 3), paciente(cli, 4)
    cli.post("/api/v1/lista-espera", json={"paciente_id": a, "tipo_profissional": "medico", "prioridade": 3})
    cli.post("/api/v1/lista-espera", json={"paciente_id": b, "tipo_profissional": "medico", "prioridade": 1})
    cli.post("/api/v1/lista-espera", json={"paciente_id": d, "tipo_profissional": "medico", "prioridade": 1})
    return vagas, c, a, b, d


def test_ct030_cancelar_oferece_ao_mais_prioritario(cli):  # RF-030, RF-031, RN-06
    vagas, c, a, b, d = _cenario_lista(cli)
    r = cli.post(f"/api/v1/consultas/{c['id']}/cancelamento").json()
    assert r["consulta"]["status"] == "CANCELADA"
    oferta = r["oferta_lista_espera"]
    assert oferta["paciente"] == "Paciente Teste 3"  # prioridade 1, entrou antes de "4"
    assert oferta["expira_em"] == "2027-01-11T10:00:00"
    livres = cli.get("/api/v1/vagas?data=2027-01-14").json()
    assert vagas[0]["id"] not in [v["id"] for v in livres]  # reservada enquanto a oferta vale
    assert agendar(cli, vagas[0]["id"], a).json()["type"] == "/problemas/vaga-reservada"


def test_ct031_aceite_cria_consulta_vinda_da_lista(cli):  # RF-031
    vagas, c, a, b, d = _cenario_lista(cli)
    oferta = cli.post(f"/api/v1/consultas/{c['id']}/cancelamento").json()["oferta_lista_espera"]
    nova = cli.post(f"/api/v1/ofertas/{oferta['id']}/aceite")
    assert nova.status_code == 201
    assert nova.json()["origem_lista_espera"] is True and nova.json()["paciente_id"] == b
    assert cli.post(f"/api/v1/ofertas/{oferta['id']}/aceite").status_code == 409
    fila = cli.get("/api/v1/lista-espera?tipo=medico").json()
    assert b not in [f["paciente_id"] for f in fila]


def test_ct032_recusa_e_expiracao_passam_ao_proximo(cli, rel):  # RF-031
    vagas, c, a, b, d = _cenario_lista(cli)
    o1 = cli.post(f"/api/v1/consultas/{c['id']}/cancelamento").json()["oferta_lista_espera"]
    o2 = cli.post(f"/api/v1/ofertas/{o1['id']}/recusa").json()["proxima_oferta"]
    assert o2["paciente"] == "Paciente Teste 4"
    rel.agora = SEG + timedelta(hours=2, minutes=1)
    assert cli.post("/api/v1/jobs/lembretes").json()["ofertas_expiradas"] == 1
    o3 = cli.get(f"/api/v1/ofertas/{o2['id'] + 1}").json()
    assert o3["paciente"] == "Paciente Teste 2" and o3["status"] == "PENDENTE"


def test_ct033_cancelamento_com_menos_de_24h_nao_oferece(cli, rel):  # RN-05
    vagas, c, *_ = _cenario_lista(cli)
    rel.agora = datetime(2027, 1, 13, 12, 0)  # 20h antes
    r = cli.post(f"/api/v1/consultas/{c['id']}/cancelamento").json()
    assert r["oferta_lista_espera"] is None
    assert vagas[0]["id"] in [v["id"] for v in cli.get("/api/v1/vagas?data=2027-01-14").json()]


def test_ct034_paciente_cancela_pelo_link_e_libera_vaga(cli):  # RF-021, RF-030
    vagas, c, *_ = _cenario_lista(cli)
    r = cli.post(f"/api/v1/confirmacoes/{c['token']}", json={"acao": "cancelar"}).json()
    assert r["status"] == "CANCELADA" and r["vaga_oferecida_a_lista_espera"] is True
    lembs = cli.get(f"/api/v1/lembretes?consulta_id={c['id']}").json()
    assert {l["status"] for l in lembs} == {"CANCELADO"}


def test_ct035_nao_entra_duas_vezes_na_lista(cli):  # RF-032
    pac = paciente(cli)
    corpo = {"paciente_id": pac, "tipo_profissional": "dentista", "prioridade": 2}
    assert cli.post("/api/v1/lista-espera", json=corpo).status_code == 201
    assert cli.post("/api/v1/lista-espera", json=corpo).status_code == 409


# ---------------------------------------------------------------- presença, gestão e auditoria

def test_ct040_presenca_falta_e_horarios(cli, rel):  # RF-040, RN-07
    vagas = agenda(cli, profissional(cli))
    p1, p2 = paciente(cli, 1), paciente(cli, 2)
    c1 = agendar(cli, vagas[0]["id"], p1).json()  # 08:00
    c2 = agendar(cli, vagas[1]["id"], p2).json()  # 08:20
    rel.agora = datetime(2027, 1, 14, 7, 40)
    assert cli.post(f"/api/v1/consultas/{c1['id']}/presenca", json={"compareceu": True}).json()["status"] == "COMPARECEU"
    assert cli.post(f"/api/v1/consultas/{c2['id']}/presenca", json={"compareceu": False}).status_code == 422
    rel.agora = datetime(2027, 1, 14, 8, 25)
    assert cli.post(f"/api/v1/consultas/{c2['id']}/presenca", json={"compareceu": False}).json()["status"] == "FALTOU"
    assert cli.post(f"/api/v1/consultas/{c2['id']}/presenca", json={"compareceu": True}).status_code == 409


def test_ct041_faltosos_por_microarea(cli, rel):  # RF-041
    vagas = agenda(cli, profissional(cli))
    p1, p2 = paciente(cli, 1, micro="02"), paciente(cli, 2, micro="05")
    c1 = agendar(cli, vagas[0]["id"], p1).json()
    agendar(cli, vagas[1]["id"], p2)
    rel.agora = datetime(2027, 1, 14, 12, 0)
    cli.post(f"/api/v1/consultas/{c1['id']}/presenca", json={"compareceu": False})
    f = cli.get("/api/v1/faltosos?inicio=2027-01-11&fim=2027-01-15").json()
    assert f == [{"microarea": "02", "faltosos": [{"paciente": "Paciente Teste 1", "telefone": "(11) *****-0001",
                                                     "data": "2027-01-14T08:00:00", "profissional": "medico"}]}]


def test_ct050_indicadores(cli, rel):  # RF-050, RN-08
    vagas = agenda(cli, profissional(cli), fim="10:00")  # 6 vagas
    pacs = [paciente(cli, n) for n in range(1, 6)]
    cs = [agendar(cli, vagas[i]["id"], pacs[i]).json() for i in range(5)]
    cli.post(f"/api/v1/confirmacoes/{cs[0]['token']}", json={"acao": "confirmar"})
    cli.post(f"/api/v1/consultas/{cs[4]['id']}/cancelamento")  # cancelada com folga
    rel.agora = datetime(2027, 1, 14, 12, 0)
    for c, foi in zip(cs[:4], (True, True, True, False)):
        cli.post(f"/api/v1/consultas/{c['id']}/presenca", json={"compareceu": foi})
    k = cli.get("/api/v1/indicadores?inicio=2027-01-14&fim=2027-01-14").json()
    assert (k["presencas"], k["faltas"], k["absenteismo_pct"]) == (3, 1, 25.0)
    assert k["confirmacao_pct"] == 25.0          # 1 de 4 não canceladas
    assert k["canceladas_com_24h"] == 1 and k["reaproveitamento_pct"] == 0.0
    assert k["agendamento_remoto_pct"] == 0.0


def test_ct060_auditoria_registra_e_e_somente_inclusao(cli, tmp_path):  # RF-060, RNF-AUD-01
    vagas = agenda(cli, profissional(cli))
    c = cli.post("/api/v1/consultas", json={"vaga_id": vagas[0]["id"], "paciente_id": paciente(cli)},
                 headers={"Authorization": "Bearer " + login(cli, "recepcao")}).json()
    trilha = cli.get(f"/api/v1/auditoria?entidade=consulta&entidade_id={c['id']}").json()
    assert trilha[0]["acao"] == "AGENDAR" and trilha[0]["ator"] == "recepcao:recepcao"
    con = db.conectar(str(tmp_path / "teste.db"))
    with pytest.raises(sqlite3.IntegrityError):
        con.execute("DELETE FROM auditoria")
    con.close()


def test_ct070_request_id_e_sem_cache(cli):  # RNF-OBS-01, RNF-PRIV-01
    r = cli.get("/api/v1/profissionais", headers={"X-Request-ID": "req-42"})
    assert r.headers["X-Request-ID"] == "req-42" and r.headers["Cache-Control"] == "no-store"
    assert len(cli.get("/api/v1/profissionais").headers["X-Request-ID"]) == 32


def test_ct071_contrato_openapi(cli):  # RNF-INT-01
    spec = cli.get("/openapi.json").json()
    assert spec["openapi"].startswith("3.1")
    for caminho in ("/api/v1/consultas", "/api/v1/consultas/{consulta_id}/cancelamento",
                    "/api/v1/confirmacoes/{token}", "/api/v1/ofertas/{oferta_id}/aceite", "/api/v1/indicadores"):
        assert caminho in spec["paths"]


def test_ct072_demo_seed(cli, rel):
    rel.agora = datetime(2027, 1, 11, 10, 15)
    r = cli.post("/api/v1/demo/seed")
    assert r.status_code == 200, r.text
    assert r.json()["pacientes"] == 30
    assert r.json()["consultas_historicas"] == 360
    assert r.json()["tarefas_abertas"] == 3 and r.json()["ofertas_pendentes"] == 1
    assert cli.post("/api/v1/demo/seed").status_code == 409
    con = db.conectar()
    try:
        estados = {row["status"] for row in con.execute("SELECT DISTINCT status FROM consultas")}
        regioes = {row["microarea"] for row in con.execute("SELECT DISTINCT microarea FROM pacientes")}
    finally:
        con.close()
    assert {R.AGENDADA, R.CONFIRMADA, R.COMPARECEU, R.FALTOU, R.CANCELADA} <= estados
    assert regioes == {"Bom Jesus", "Bairro de Fátima", "Estrelas", "Sagrada Família"}
    assert {t["tipo"] for t in cli.get("/api/v1/tarefas").json()} == {"LIGAR", "REMARCAR", "RESPONDER"}
    assert any(item["status"] == "OFERTADO" for item in cli.get("/api/v1/lista-espera").json())
    env = cli.post("/api/v1/jobs/lembretes").json()["enviados"]
    assert len(env) >= 1
    k = cli.get("/api/v1/indicadores?inicio=2026-12-01&fim=2027-01-10").json()
    assert 20 <= k["absenteismo_pct"] <= 40


def test_base_teste_carregada_automaticamente_em_banco_vazio(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENDAUBS_DB", str(tmp_path / "auto-seed.db"))
    monkeypatch.setenv("AGENDAUBS_DEMO", "1")
    monkeypatch.setenv("AGENDAUBS_AUTO_SEED", "1")
    monkeypatch.setenv("AGENDAUBS_WORKER", "0")

    with TestClient(app):
        con = db.conectar()
        try:
            assert con.execute("SELECT COUNT(*) FROM pacientes").fetchone()[0] == 30
            assert con.execute("SELECT COUNT(*) FROM profissionais").fetchone()[0] == 3
        finally:
            con.close()
    with TestClient(app):
        con = db.conectar()
        try:
            assert con.execute("SELECT COUNT(*) FROM pacientes").fetchone()[0] == 30
            assert con.execute("SELECT COUNT(*) FROM profissionais").fetchone()[0] == 3
        finally:
            con.close()


# ---------------------------------------------------------------- regras puras

def test_maquina_de_estados():
    assert R.pode_transicionar("AGENDADA", "CONFIRMADA")
    assert R.pode_transicionar("AGENDADA", "COMPARECEU")
    assert not R.pode_transicionar("CANCELADA", "AGENDADA")
    assert not R.pode_transicionar("FALTOU", "COMPARECEU")


def test_absenteismo_sem_base():
    assert R.absenteismo(0, 0) is None
    assert R.absenteismo(7, 3) == 30.0


# ---------------------------------------------------------------- login e perfis (RNF-SEC-02)

def test_ct080_sem_token_401_e_token_falso(cli):  # RNF-SEC-02
    assert cli.get("/api/v1/profissionais", headers={"Authorization": ""}).status_code == 401
    r = cli.get("/api/v1/profissionais", headers={"Authorization": "Bearer abc.def"})
    assert r.status_code == 401 and r.json()["type"] == "/problemas/token-invalido"


def test_ct081_senha_errada(cli):  # RNF-SEC-02
    r = cli.post("/api/v1/auth/login", json={"login": "gerente", "senha": "errada"})
    assert r.status_code == 401
    assert cli.get("/api/v1/auditoria").json()[0]["acao"] == "LOGIN_FALHOU"


def test_ct082_perfis(cli):  # RNF-SEC-02
    rec = {"Authorization": "Bearer " + login(cli, "recepcao")}
    acs = {"Authorization": "Bearer " + login(cli, "acs")}
    assert cli.get("/api/v1/indicadores?inicio=2027-01-01&fim=2027-01-31", headers=rec).status_code == 403
    assert cli.post("/api/v1/agendas", headers=rec, json={"profissional_id": 1, "data": "2027-01-14",
                                                           "inicio": "08:00", "fim": "09:00"}).status_code == 403
    assert cli.get("/api/v1/faltosos?inicio=2027-01-01&fim=2027-01-31", headers=acs).status_code == 200
    assert cli.get("/api/v1/pacientes", headers=acs).status_code == 403  # ACS não vê o cadastro todo
    assert cli.get("/api/v1/pacientes", headers=rec).status_code == 200


def test_ct083_link_do_paciente_nao_exige_login(cli):  # RF-021
    vagas = agenda(cli, profissional(cli))
    c = agendar(cli, vagas[0]["id"], paciente(cli)).json()
    r = cli.post(f"/api/v1/confirmacoes/{c['token']}", json={"acao": "confirmar"}, headers={"Authorization": ""})
    assert r.status_code == 200


def test_ct084_senha_guardada_como_hash(cli, tmp_path):  # RNF-SEC-01
    con = db.conectar(str(tmp_path / "teste.db"))
    u = con.execute("SELECT * FROM usuarios WHERE login = 'gerente'").fetchone()
    con.close()
    assert "gerente123" not in u["senha_hash"] and len(u["senha_hash"]) == 64


# ---------------------------------------------------------------- FHIR R4 (RNF-INT-03)

try:
    from fhir.resources.R4B.appointment import Appointment as FhirAppointment  # noqa: E402
    from fhir.resources.R4B.bundle import Bundle as FhirBundle  # noqa: E402
    from fhir.resources.R4B.capabilitystatement import CapabilityStatement as FhirCapability  # noqa: E402
    from fhir.resources.R4B.patient import Patient as FhirPatient  # noqa: E402
    from fhir.resources.R4B.practitioner import Practitioner as FhirPractitioner  # noqa: E402
    from fhir.resources.R4B.schedule import Schedule as FhirSchedule  # noqa: E402
    TEM_FHIR = True
except ImportError:
    TEM_FHIR = False


@pytest.mark.skipif(not TEM_FHIR, reason="Instale fhir.resources para validação de modelos")
def test_ct090_recursos_fhir_validos(cli, rel):  # RNF-INT-03
    prof = profissional(cli)
    vagas = agenda(cli, prof)
    pac = paciente(cli)
    c = agendar(cli, vagas[0]["id"], pac).json()
    r = cli.get(f"/fhir/Appointment/{c['id']}")
    assert r.headers["content-type"].startswith("application/fhir+json")
    ap = FhirAppointment.model_validate(r.json())  # falha se não for um Appointment FHIR válido
    assert ap.status == "booked" and ap.participant[0].status == "needs-action"
    FhirPatient.model_validate(cli.get(f"/fhir/Patient/{pac}").json())
    FhirPractitioner.model_validate(cli.get(f"/fhir/Practitioner/{prof}").json())
    FhirSchedule.model_validate(cli.get(f"/fhir/Schedule/{prof}").json())
    FhirCapability.model_validate(cli.get("/fhir/metadata").json())
    slots = FhirBundle.model_validate(cli.get("/fhir/Slot?date=2027-01-14").json())
    assert [e.resource.status for e in slots.entry] == ["busy", "free", "free"]


def test_ct091_status_fhir_acompanham_a_consulta(cli, rel):  # RNF-INT-03, seção 7.5
    vagas = agenda(cli, profissional(cli))
    p1, p2 = paciente(cli, 1), paciente(cli, 2)
    c1 = agendar(cli, vagas[0]["id"], p1).json()
    c2 = agendar(cli, vagas[1]["id"], p2).json()
    cli.post(f"/api/v1/confirmacoes/{c1['token']}", json={"acao": "confirmar"})
    assert cli.get(f"/fhir/Appointment/{c1['id']}").json()["participant"][0]["status"] == "accepted"
    rel.agora = datetime(2027, 1, 14, 9, 0)
    cli.post(f"/api/v1/consultas/{c1['id']}/presenca", json={"compareceu": True})
    cli.post(f"/api/v1/consultas/{c2['id']}/presenca", json={"compareceu": False})
    b = cli.get("/fhir/Appointment?date=2027-01-14").json()
    assert {e["resource"]["id"]: e["resource"]["status"] for e in b["entry"]} == {str(c1["id"]): "fulfilled",
                                                                                   str(c2["id"]): "noshow"}


@pytest.mark.skipif(not TEM_FHIR, reason="Instale fhir.resources para validação de modelos")
def test_ct092_lista_de_espera_como_waitlist(cli):  # RNF-INT-03
    pac = paciente(cli)
    cli.post("/api/v1/lista-espera", json={"paciente_id": pac, "tipo_profissional": "medico", "prioridade": 1})
    b = FhirBundle.model_validate(cli.get("/fhir/Appointment?status=waitlist").json())
    assert b.total == 1 and b.entry[0].resource.status == "waitlist" and b.entry[0].resource.priority == 1
    assert cli.get("/fhir/Appointment/999").json()["resourceType"] == "OperationOutcome"
    acs = {"Authorization": "Bearer " + login(cli, "acs")}
    assert cli.get("/fhir/Appointment?status=waitlist", headers=acs).status_code == 403


# ---------------------------------------------------------------- IA: respostas do paciente e tarefas (RF-090 a RF-094)

from app import ia  # noqa: E402


def canal(cli):
    return {"Authorization": "Bearer " + login(cli, "integracao")}


def responder(cli, texto, tel="11999990001"):
    r = cli.post("/api/v1/mensagens/recebidas", json={"telefone": tel, "texto": texto}, headers=canal(cli))
    assert r.status_code == 200, r.text
    return r.json()


@pytest.mark.parametrize("texto,esperado", [
    ("sim, vou sim", "confirmar"), ("Confirmo!", "confirmar"),
    ("não vou poder ir", "cancelar"), ("pode cancelar", "cancelar"),
    ("dá pra mudar pra quinta?", "remarcar"), ("qual o endereço do posto?", "outro"),
])
def test_ct100_classificador_entende_intencoes(texto, esperado):  # RF-090
    assert ia.interpretar(texto)["intencao_provavel"] == esperado


@pytest.mark.parametrize("texto", [
    "só quero saber que horas",
    "que horas está marcada minha consulta?",
    "qual dia ficou minha consulta?",
    "você sabe me dizer o horário?",
])
def test_pergunta_sobre_horario_nao_vira_pedido_de_remarcacao(texto):
    leitura = ia.interpretar(texto)
    assert leitura["intencao"] == "outro"
    assert leitura["automatico"] is False


def test_ct101_ia_nao_age_sozinha_sem_confianca():  # ADR-07
    r = ia.interpretar("hmm")
    assert r["automatico"] is False or r["intencao"] == "outro"
    assert set(r["probabilidades"]) == set(ia.INTENCOES)


def test_ct102_resposta_sim_confirma_sozinha(cli):  # RF-090, RF-091, RNF-PRIV-01
    vagas = agenda(cli, profissional(cli))
    c = agendar(cli, vagas[0]["id"], paciente(cli)).json()
    r = responder(cli, "sim vou")
    assert r["acao"] == "CONFIRMOU" and r["consulta_id"] == c["id"]
    # Fase 03, decisão 6.3: a confirmação agora explica como corrigir engano, remarcar ou cancelar.
    assert r["resposta_automatica"] == (
        "Obrigado, Paciente! Sua consulta de 14/01 às 08:00 está confirmada. "
        "Se confirmou por engano, abra Minhas consultas no portal para remarcar ou cancelar, "
        "ou procure a recepção. O cancelamento exige sua confirmação.")
    assert cli.get(f"/api/v1/consultas/{c['id']}").json()["status"] == "CONFIRMADA"


def test_ct103_resposta_nao_cancela_e_oferece_vaga(cli):  # RF-091, RF-031
    vagas, c, a, b, d = _cenario_lista(cli)
    r = responder(cli, "não vou conseguir ir")
    assert r["acao"] == "PEDIR_CANCELAMENTO" and r["vaga_oferecida_a_lista_espera"] is False
    assert cli.get(f"/api/v1/consultas/{c['id']}").json()["status"] == "AGENDADA"
    assert cli.post(f"/api/v1/confirmacoes/{c['token']}", json={"acao":"cancelar"}).status_code == 200
    assert cli.get(f"/api/v1/consultas/{c['id']}").json()["status"] == "CANCELADA"


def test_ct104_remarcar_vira_tarefa_e_mantem_consulta(cli):  # RF-091, RF-092
    vagas = agenda(cli, profissional(cli))
    c = agendar(cli, vagas[0]["id"], paciente(cli)).json()
    r = responder(cli, "tem como mudar pra outro dia?")
    assert r["acao"] == "TAREFA_REMARCAR" and r["tarefa_id"]
    t = cli.get("/api/v1/tarefas").json()
    assert t[0]["tipo"] == "REMARCAR" and t[0]["telefone"] == "11999990001"
    assert cli.get(f"/api/v1/consultas/{c['id']}").json()["status"] == "AGENDADA"


def test_ct105_duvida_vai_para_recepcao(cli):  # RF-092, ADR-07
    vagas = agenda(cli, profissional(cli))
    agendar(cli, vagas[0]["id"], paciente(cli))
    r = responder(cli, "preciso levar algum exame?")
    assert r["acao"] == "TAREFA_RESPONDER"
    assert cli.get("/api/v1/tarefas").json()[0]["tipo"] == "RESPONDER"


def test_pergunta_sobre_horario_vai_para_recepcao(cli):
    vagas = agenda(cli, profissional(cli))
    c = agendar(cli, vagas[0]["id"], paciente(cli)).json()
    r = responder(cli, "só quero saber que horas")
    assert r["acao"] == "TAREFA_RESPONDER"
    assert cli.get(f"/api/v1/consultas/{c['id']}").json()["status"] == "AGENDADA"


def test_ct106_sem_resposta_ate_12h_vira_ligacao(cli, rel):
    vagas = agenda(cli, profissional(cli))
    p1, p2 = paciente(cli, 1), paciente(cli, 2)
    c1 = agendar(cli, vagas[0]["id"], p1).json()  # não responde
    c2 = agendar(cli, vagas[1]["id"], p2).json()
    responder(cli, "confirmo", tel="11999990002")
    rel.agora = datetime(2027, 1, 13, 21, 0)  # 11h antes
    assert cli.post("/api/v1/jobs/lembretes").json()["tarefas_criadas"] == 1
    assert cli.post("/api/v1/jobs/lembretes").json()["tarefas_criadas"] == 0  # não duplica
    t = cli.get("/api/v1/tarefas").json()
    assert [x["consulta_id"] for x in t] == [c1["id"]] and t[0]["tipo"] == "LIGAR"
    rec = {"Authorization": "Bearer " + login(cli, "recepcao")}
    r = cli.post(f"/api/v1/tarefas/{t[0]['id']}/conclusao", json={"resultado": "confirmou"}, headers=rec)
    assert r.status_code == 200 and r.json()["tarefa"]["concluida_por"] == "recepcao:recepcao"
    assert cli.get(f"/api/v1/consultas/{c1['id']}").json()["status"] == "CONFIRMADA"
    assert cli.get("/api/v1/tarefas").json() == []
    assert c2["status"] == "AGENDADA"


def test_ct107_telefone_sem_consulta_e_permissoes(cli):  # RF-092, RNF-SEC-02
    r = responder(cli, "oi", tel="11988887777")
    assert r["acao"] == "SEM_CONSULTA" and r["tarefa_id"]
    rec = {"Authorization": "Bearer " + login(cli, "recepcao")}
    assert cli.post("/api/v1/mensagens/recebidas", json={"telefone": "11988887777", "texto": "oi"},
                    headers=rec).status_code == 403


def test_ct108_indicadores_da_ia(cli):  # RF-094
    vagas = agenda(cli, profissional(cli))
    agendar(cli, vagas[0]["id"], paciente(cli, 1))
    agendar(cli, vagas[1]["id"], paciente(cli, 2))
    responder(cli, "sim", tel="11999990001")
    responder(cli, "qual o endereço?", tel="11999990002")
    k = cli.get("/api/v1/indicadores?inicio=2027-01-11&fim=2027-01-14").json()
    assert (k["mensagens_recebidas"], k["resolvidas_pela_ia_pct"], k["tarefas_abertas"]) == (2, 50.0, 1)


def test_ct109_metricas_do_modelo():  # RNF-IA-01
    from ml.avaliar import avaliar
    m = avaliar(repeticoes=2)
    assert m["precisao_intencoes_sem_tarefa_pct"] >= 95
    assert m["intencoes_cancelar_incorretas_por_mil"] <= 5
