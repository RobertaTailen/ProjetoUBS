"""Decisões autorizadas da Fase 03: urgência, antecipação e confirmação informativa."""
import sqlite3
from concurrent.futures import ThreadPoolExecutor

import pytest

from app import db
from app.ia import emergencia
from app.privacidade import configuracao, texto_para_registro
from tests.test_api import agenda, agendar, cli, paciente, profissional, rel, responder  # noqa: F401


@pytest.mark.parametrize("texto,categoria", [
    ("queria dormir e nao acordar mais", "autoagressao"),
    ("minha vida não vale a pena", "autoagressao"),
    ("a boca dele entortou e não fala direito", "medica"),
    ("minha vida nao tem mais sentido", "autoagressao"),
    ("todos ficariam melhor sem mim", "autoagressao"),
    ("queria deitar e não acordar", "autoagressao"),
    ("Queria deitar e nunca mais acordar", "autoagressao"),
    ("Estou me ferindo neste momento", "autoagressao"),
    ("o rosto ficou entortado e a fala enrolada", "medica"),
])
def test_risco_residual_regressao(texto, categoria):
    assert emergencia.detectar(texto) == categoria


@pytest.mark.parametrize("texto", ["vou dormir cedo para acordar e ir", "a consulta não vale a pena",
                                   "preciso de outro horário", "meu celular não fala direito"])
def test_contexto_administrativo_nao_e_risco(texto):
    assert emergencia.detectar(texto) is None


def cenario(cli, mesma_data=False):
    prof = profissional(cli)
    cedo = agenda(cli, prof)[0]
    depois = agenda(cli, prof, data="2027-01-14" if mesma_data else "2027-01-18", ini="10:00", fim="11:00")[-1]
    pid = paciente(cli)
    anterior = agendar(cli, depois["id"], pid).json()
    le = cli.post("/api/v1/lista-espera", json={"paciente_id": pid, "tipo_profissional": "medico"}).json()
    outra = cli.post("/api/v1/lista-espera", json={"paciente_id": pid, "tipo_profissional": "dentista"}).json()
    dono = agendar(cli, cedo["id"], paciente(cli, 2)).json()
    oferta = cli.post(f"/api/v1/consultas/{dono['id']}/cancelamento").json()["oferta_lista_espera"]
    assert oferta and oferta["lista_espera_id"] == le["id"]
    return anterior, oferta, outra


@pytest.mark.parametrize("mesma_data", [False, True])
def test_antecipacao_substitui_sem_duplicar(cli, mesma_data):
    anterior, oferta, outra = cenario(cli, mesma_data)
    r = cli.post(f"/api/v1/ofertas/{oferta['id']}/aceite")
    assert r.status_code == 201, r.text
    assert cli.get(f"/api/v1/consultas/{anterior['id']}").json()["status"] == "CANCELADA"
    con = db.conectar()
    try:
        assert con.execute("SELECT COUNT(*) FROM consultas WHERE paciente_id=? AND status IN ('AGENDADA','CONFIRMADA')",
                           (anterior["paciente_id"],)).fetchone()[0] == 1
        assert con.execute("SELECT status FROM lista_espera WHERE id=?", (outra["id"],)).fetchone()[0] == "AGUARDANDO"
        assert con.execute("SELECT COUNT(*) FROM auditoria WHERE acao='ANTECIPAR'").fetchone()[0] == 1
    finally:
        con.close()


def test_falha_preserva_consulta_oferta_lembretes_e_fila(cli):
    anterior, oferta, _ = cenario(cli)
    con = db.conectar()
    with con:
        con.execute("CREATE TRIGGER falha_teste BEFORE INSERT ON auditoria WHEN NEW.acao='AGENDAR' "
                    "BEGIN SELECT RAISE(ABORT,'falha sintetica'); END")
    con.close()
    r = cli.post(f"/api/v1/ofertas/{oferta['id']}/aceite")
    assert r.status_code == 500
    assert cli.get(f"/api/v1/consultas/{anterior['id']}").json()["status"] == "AGENDADA"
    assert cli.get(f"/api/v1/ofertas/{oferta['id']}").json()["status"] == "PENDENTE"
    assert all(l["status"] == "PENDENTE" for l in cli.get(f"/api/v1/lembretes?consulta_id={anterior['id']}").json())


def test_aceites_concorrentes_nao_duplicam_substituicao(cli):
    _, oferta, _ = cenario(cli)
    with ThreadPoolExecutor(2) as pool:
        codigos = list(pool.map(lambda _: cli.post(f"/api/v1/ofertas/{oferta['id']}/aceite").status_code, range(2)))
    assert sorted(codigos) == [201, 409]


def test_oferta_forjada_incompativel_nao_cancela_original(cli):
    anterior, oferta, _ = cenario(cli)
    con = db.conectar()
    with con:
        con.execute("UPDATE lista_espera SET tipo_profissional='dentista' WHERE id=?", (oferta["lista_espera_id"],))
    con.close()
    assert cli.post(f"/api/v1/ofertas/{oferta['id']}/aceite").status_code == 409
    assert cli.get(f"/api/v1/consultas/{anterior['id']}").json()["status"] == "AGENDADA"


def test_oferta_que_deixou_de_antecipar_preserva_original(cli):
    anterior, oferta, _ = cenario(cli)
    con = db.conectar()
    with con:
        con.execute("UPDATE vagas SET inicio='2027-01-13T08:00:00',fim='2027-01-13T08:20:00' WHERE id=?",
                    (anterior["vaga_id"],))
    con.close()
    r = cli.post(f"/api/v1/ofertas/{oferta['id']}/aceite")
    assert r.status_code == 409 and "vaga-nao-antecipa" in r.text
    assert cli.get(f"/api/v1/consultas/{anterior['id']}").json()["status"] == "AGENDADA"


def test_mais_de_uma_consulta_equivalente_pede_pessoa(cli):
    anterior, oferta, _ = cenario(cli)
    con = db.conectar()
    prof = con.execute("SELECT profissional_id FROM vagas WHERE id=?", (anterior["vaga_id"],)).fetchone()[0]
    con.close()
    v = agenda(cli, prof, data="2027-01-19")[0]
    assert agendar(cli, v["id"], anterior["paciente_id"]).status_code == 201
    r = cli.post(f"/api/v1/ofertas/{oferta['id']}/aceite")
    assert r.status_code == 409 and "antecipacao-ambigua" in r.text
    assert cli.get(f"/api/v1/consultas/{anterior['id']}").json()["status"] == "AGENDADA"


def test_vaga_ocupada_depois_da_oferta_nao_perde_original(cli):
    anterior, oferta, _ = cenario(cli)
    con = db.conectar()
    with con:
        con.execute("INSERT INTO consultas(vaga_id,paciente_id,status,canal_origem,token,criada_em) "
                    "VALUES (?,2,'AGENDADA','recepcao','corrida-sintetica','2027-01-11T08:00:00')", (oferta["vaga_id"],))
    con.close()
    assert cli.post(f"/api/v1/ofertas/{oferta['id']}/aceite").status_code == 409
    assert cli.get(f"/api/v1/consultas/{anterior['id']}").json()["status"] == "AGENDADA"


def test_confirmacao_explica_correcao_sem_cancelar(cli):
    v = agenda(cli, profissional(cli))[0]
    c = agendar(cli, v["id"], paciente(cli)).json()
    r = responder(cli, "vou comparecer")
    assert all(t in r["resposta_automatica"] for t in ("engano", "remarcar", "cancelar", "recepção"))
    cli.get(f"/api/v1/confirmacoes/{c['token']}")
    assert cli.get(f"/api/v1/consultas/{c['id']}").json()["status"] == "CONFIRMADA"


def test_privacidade_sem_politica_automatica(monkeypatch):
    monkeypatch.delenv("AGENDAUBS_RETENCAO_TEXTO_DIAS_PROPOSTA", raising=False)
    assert configuracao().retencao_texto_dias_proposta is None
    monkeypatch.setenv("AGENDAUBS_RETENCAO_TEXTO_DIAS_PROPOSTA", "30")
    assert configuracao().retencao_texto_dias_proposta == 30
    assert not configuracao().exclusao_automatica and configuracao().base_legal == "pendente-dpo"
    monkeypatch.setenv("AGENDAUBS_ARMAZENAR_TEXTO", "0")
    assert "sintetico" not in texto_para_registro("segredo sintetico")
    monkeypatch.setenv("AGENDAUBS_RETENCAO_TEXTO_DIAS_PROPOSTA", "0")
    with pytest.raises(ValueError):
        configuracao()
