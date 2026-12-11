"""Router real sobre serviços sintéticos, sem ativar geração ou modificar o domínio."""
import json
import threading

import pytest

from app import db
from app.ia.routing_metrics import MetricasRouter
from app.servicos import ferramentas_ia
from tests.test_tools_integracao import foto, perguntar
from tests.test_portal import portal  # noqa: F401


@pytest.fixture(autouse=True)
def habilitar(monkeypatch):
    monkeypatch.setenv("AGENDAUBS_AI_ROUTER_ENABLED", "1")
    monkeypatch.setenv("AGENDAUBS_AI_ENABLED", "0")
    monkeypatch.setenv("AGENDAUBS_AI_TOOLS_ENABLED", "0")
    monkeypatch.setattr(ferramentas_ia.routing_metrics, "metricas", MetricasRouter())
    monkeypatch.setattr(ferramentas_ia, "criar_provedor", lambda: pytest.fail("Router local não pode ativar LLM"))


def test_sete_servicos_sinteticos_sem_modelo_ou_mutacao(portal):
    c, p, _, g, pr = portal
    antes = foto()
    for auth, texto, nome in [(p, "Minhas consultas", "consultar_meus_agendamentos"),
        (p, "Vagas com dentista amanhã à tarde", "consultar_vagas"),
        (p, "Minha lista de espera", "consultar_lista_espera"),
        (p, "Minhas ofertas", "consultar_ofertas_disponiveis"),
        (p, "Quais documentos levar?", "buscar_conhecimento"),
        (g, "Indicadores deste mês", "consultar_indicadores"),
        (pr, "Minha agenda profissional amanhã", "consultar_agenda_profissional")]:
        r = perguntar(c, auth, texto, "/api/v1/assistente")
        assert r["modo"] == "dados_pessoais" and r["fontes"]
        assert nome not in r["resposta"] and not any(k in json.dumps(r) for k in ('"token"', '"cns"', '"telefone"'))
    assert foto() == antes
    status = c.get("/api/v1/ia/ferramentas", headers=g).json()["roteamento"]
    assert status["habilitado"] and status["generativo"] is False
    assert status["metricas"]["contagens"]["chamadas_modelo"] == 0
    assert sum(status["metricas"]["ferramentas"].values()) == 7


def test_isolamento_e_metadados_sem_dados_pessoais(portal):
    c, p, p2, g, _ = portal
    a, b = [perguntar(c, auth, "Minhas consultas") for auth in (p, p2)]
    assert a["cartoes"] != b["cartoes"]
    eventos = [json.loads(i["detalhe"]) for i in c.get("/api/v1/auditoria", headers=g).json() if i["acao"] == "AI_ROUTER"]
    assert len(eventos) == 2
    assert not any(k in json.dumps(eventos) for k in ("argumentos", "login", "paciente_id", "Minhas consultas"))


def test_ambiguidade_filtro_nao_suportado_e_escrita_preservam_estado(portal):
    c, p, *_ = portal
    antes = foto()
    for texto in ("Não quero cancelar", "Vagas hoje ou amanhã", "Minhas consultas confirmadas", "Cancele a consulta"):
        r = perguntar(c, p, texto)
        assert r["modo"] == "orientacao" and not r.get("cartoes")
    assert foto() == antes


def test_query_only_e_auditoria_fecham_em_falha(portal, monkeypatch):
    c, p, *_ = portal
    antes = foto()
    def indevida(self, con, nome, entrada):
        con.execute("UPDATE consultas SET status='CANCELADA'")
    monkeypatch.setattr(ferramentas_ia.LeiturasControladas, "_consultar", indevida)
    assert perguntar(c, p, "Minhas consultas")["modo"] == "fallback"
    assert foto() == antes
    con = db.conectar()
    with con:
        con.execute("CREATE TRIGGER falha_router BEFORE INSERT ON auditoria WHEN NEW.acao='AI_ROUTER' BEGIN SELECT RAISE(ABORT,'sintetica'); END")
    con.close()
    assert c.post("/api/v1/portal/assistente", headers=p, json={"texto": "Minhas consultas"}).status_code == 500


def test_concorrencia_rejeita_sem_fila(portal, monkeypatch):
    c, p, *_ = portal
    sem = threading.BoundedSemaphore(1)
    sem.acquire()
    monkeypatch.setattr(ferramentas_ia, "_VAGAS_ROUTER", sem)
    try:
        assert perguntar(c, p, "Minhas consultas")["modo"] == "fallback"
    finally:
        sem.release()


def test_emergencia_anterior_ao_router_e_autorizacao_painel(portal):
    c, p, _, g, pr = portal
    antes = foto()
    r = perguntar(c, p, "quero morrer")
    assert r["modo"] == "emergencia" and "192" in r["resposta"] and "188" in r["resposta"]
    depois = foto()
    for tabela in ("consultas", "lista_espera", "ofertas", "lembretes"):
        assert antes[tabela] == depois[tabela]
    assert c.get("/api/v1/ia/ferramentas", headers=p).status_code == 403
    assert c.get("/api/v1/ia/ferramentas", headers=pr).status_code == 403
    assert c.get("/api/v1/ia/ferramentas", headers=g).json()["roteamento"]["metricas"]["contagens"].get("interacoes", 0) == 0


def test_ativacao_restrita_e_configuracao_invalida(portal, monkeypatch):
    c, p, _, g, _ = portal
    monkeypatch.setenv("AGENDAUBS_AI_ROUTER_ENABLED", "0")
    assert not c.get("/api/v1/ia/ferramentas", headers=g).json()["roteamento"]["habilitado"]
    monkeypatch.setenv("AGENDAUBS_AI_ROUTER_ENABLED", "1")
    monkeypatch.setenv("AGENDAUBS_AI_ROUTER_TIMEOUT_SECONDS", "nan")
    assert not ferramentas_ia.router_habilitado()
    monkeypatch.setenv("AGENDAUBS_AI_ROUTER_TIMEOUT_SECONDS", "5")
    monkeypatch.setenv("AGENDAUBS_DEMO", "0")
    assert not ferramentas_ia.router_habilitado()
