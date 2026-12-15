"""Orquestração sobre serviços e SQLite temporário real, sem geração."""
import json
import threading

import pytest

from app import db
from app.ia.orchestration.metrics import MetricasAgentes
from app.servicos import ferramentas_ia
from tests.test_portal import portal  # noqa: F401
from tests.test_tools_integracao import foto, perguntar


@pytest.fixture(autouse=True)
def agentes(monkeypatch):
    monkeypatch.setenv("AGENDAUBS_AI_AGENTS_ENABLED","1")
    monkeypatch.setenv("AGENDAUBS_AI_ENABLED","0")
    monkeypatch.setenv("AGENDAUBS_AI_TOOLS_ENABLED","0")
    monkeypatch.setenv("AGENDAUBS_AI_ROUTER_ENABLED","0")
    monkeypatch.setattr(ferramentas_ia.agentes_metrics,"metricas",MetricasAgentes())
    monkeypatch.setattr(ferramentas_ia,"criar_provedor",lambda:pytest.fail("Agentes locais não podem gerar"))


def test_sete_leituras_e_colaboracao_usam_servicos_sem_mutacao(portal):
    c,p,_,g,pr = portal
    antes = foto()
    for auth,texto in [(p,"Minhas consultas"),(p,"Vagas com dentista amanhã"),
        (p,"Minha lista de espera"),(p,"Minhas ofertas"),(p,"Qual documento é necessário no atendimento?"),
        (pr,"Meus atendimentos hoje"),(g,"Indicadores deste mês"),
        (p,"Quais consultas tenho? Quais documentos levar?")]:
        r = perguntar(c,auth,texto,"/api/v1/assistente")
        assert r["modo"] == "dados_pessoais" and r["fontes"]
    assert foto() == antes
    painel = c.get("/api/v1/ia/ferramentas",headers=g).json()["agentes"]
    assert painel["habilitado"] and not painel["generativo"] and len(painel["registro"]) == 3
    assert painel["metricas"]["contagens"]["interacoes"] == 8
    assert painel["metricas"]["contagens"]["colaboracao"] == 1
    assert painel["metricas"]["contagens"]["chamadas_modelo"] == 0


def test_contextos_isolados_e_auditoria_sem_argumentos_ou_resultados(portal):
    c,p,p2,g,_ = portal
    a,b = [perguntar(c,auth,"Minhas consultas? Quais documentos levar?") for auth in (p,p2)]
    assert a["cartoes"] != b["cartoes"]
    eventos = [json.loads(e["detalhe"]) for e in c.get("/api/v1/auditoria",headers=g).json()
               if e["acao"] == "AI_AGENTES"]
    assert len(eventos) == 2
    assert not any(k in json.dumps(eventos) for k in ("paciente_id","login","argumentos","Minhas consultas","titular"))
    assert all(len(e["etapas"]) == 2 for e in eventos)


def test_nega_todo_plano_antes_da_primeira_leitura(portal,monkeypatch):
    c,p,_,g,_ = portal
    def nunca(*args): pytest.fail("Nenhuma leitura deve começar")
    monkeypatch.setattr(ferramentas_ia.LeiturasControladas,"ler",nunca)
    r = perguntar(c,p,"Quais documentos levar? Indicadores deste mês")
    assert r["modo"] == "fallback" and not r["fontes"]
    e = c.get("/api/v1/ia/ferramentas",headers=g).json()["agentes"]["metricas"]["contagens"]
    assert e["bloqueio"] == 1


def test_query_only_e_falha_de_auditoria_fecham_resposta(portal,monkeypatch):
    c,p,*_ = portal
    antes = foto()
    def indevida(self,con,nome,p):
        con.execute("UPDATE consultas SET status='CANCELADA'")
    with monkeypatch.context() as escopo:
        escopo.setattr(ferramentas_ia.LeiturasControladas,"_consultar",indevida)
        assert perguntar(c,p,"Minhas consultas")["modo"] == "fallback" and foto() == antes
    con = db.conectar()
    with con:
        con.execute("CREATE TRIGGER falha_agentes BEFORE INSERT ON auditoria WHEN NEW.acao='AI_AGENTES' BEGIN SELECT RAISE(ABORT,'sintetica'); END")
    con.close()
    r = c.post("/api/v1/portal/assistente",headers=p,json={"texto":"Minhas consultas"})
    assert r.status_code == 500 and "cartoes" not in r.text


def test_padroes_e_ativacao_experimental_restrita(portal,monkeypatch):
    c,p,_,g,_ = portal
    monkeypatch.delenv("AGENDAUBS_AI_AGENTS_ENABLED")
    assert not ferramentas_ia.agentes_habilitados()
    assert not c.get("/api/v1/ia/ferramentas",headers=g).json()["agentes"]["habilitado"]
    monkeypatch.setenv("AGENDAUBS_AI_AGENTS_ENABLED","1")
    monkeypatch.setenv("AGENDAUBS_AI_AGENTS_TIMEOUT_SECONDS","nan")
    assert not ferramentas_ia.agentes_habilitados()
    monkeypatch.setenv("AGENDAUBS_AI_AGENTS_TIMEOUT_SECONDS","5")
    monkeypatch.setenv("AGENDAUBS_DEMO","0")
    assert not ferramentas_ia.agentes_habilitados()


def test_sem_fila_e_preservacao_de_consultas_legadas(portal,monkeypatch):
    c,p,_,g,_ = portal
    for texto in ("Qual é minha próxima consulta?","Quantas vezes faltei?"):
        r = perguntar(c,p,texto)
        assert r["modo"] == "dados_pessoais" and "cartoes" not in r
    sem = threading.BoundedSemaphore(1)
    sem.acquire()
    monkeypatch.setattr(ferramentas_ia,"_VAGAS_ROUTER",sem)
    try:
        assert perguntar(c,p,"Minhas consultas")["modo"] == "fallback"
    finally: sem.release()
    m = c.get("/api/v1/ia/ferramentas",headers=g).json()["agentes"]["metricas"]
    assert m["contagens"]["interacoes"] == 1 and m["contagens"]["fallback"] == 1


def test_emergencia_antes_de_agentes_e_painel_exclusivo(portal):
    c,p,_,g,pr = portal
    antes = foto()
    r = perguntar(c,p,"quero me matar; minhas consultas")
    assert r["modo"] == "emergencia" and "192" in r["resposta"] and "188" in r["resposta"]
    depois = foto()
    assert antes["consultas"] == depois["consultas"]
    assert len(depois["tarefas"]) >= len(antes["tarefas"])
    assert c.get("/api/v1/ia/ferramentas",headers=p).status_code == 403
    assert c.get("/api/v1/ia/ferramentas",headers=pr).status_code == 403
    m = c.get("/api/v1/ia/ferramentas",headers=g).json()["agentes"]["metricas"]
    assert m["contagens"].get("interacoes",0) == 0


def test_proxima_consulta_composta_nao_oculta_pergunta_institucional(portal):
    c,p,*_ = portal
    r = perguntar(c,p,"Qual é minha próxima consulta? Quais documentos levar?")
    assert len(r["fontes"]) == 2 and "documentos" in r["resposta"].lower()
    assert "Nenhuma alteração" in r["resposta"]


def test_contratos_fhir_rest_e_sem_geracao_com_ia_habilitada(portal,monkeypatch):
    c,p,_,g,_ = portal
    monkeypatch.setenv("AGENDAUBS_AI_ENABLED","1")
    monkeypatch.setenv("AGENDAUBS_AI_PROVIDER","lmstudio")
    assert perguntar(c,p,"Minhas consultas")["modo"] == "dados_pessoais"
    doc = c.get("/openapi.json").json()
    assert sum(m in ("get","post","put","patch","delete") for o in doc["paths"].values() for m in o) == 54
    assert "agentes" not in doc["components"]["schemas"]["PainelFerramentas"].get("required",[])
    assert c.get("/api/v1/ia/ferramentas",headers=g).json()["agentes"]["generativo"] is False


def test_painel_separa_avaliacao_sintetica_e_nao_expoe_bruto(tmp_path,monkeypatch):
    p = tmp_path/"relatorio.json"
    monkeypatch.setattr(ferramentas_ia,"RELATORIO_AGENTES",p)
    assert ferramentas_ia.avaliacao_agentes() is None
    for conteudo in ('null', '{"orquestrado":[]}', '{"sem_campo":1}', 'invalido'):
        p.write_text(conteudo,encoding="utf-8")
        assert ferramentas_ia.avaliacao_agentes() is None
    p.write_text(json.dumps({"orquestrado":{"amostra":2,"conclusao_correta":.5,
        "detalhes":[{"texto":"nao-expor"}]}}),encoding="utf-8")
    assert ferramentas_ia.avaliacao_agentes()["amostra"] == 2
    assert "nao-expor" not in json.dumps(ferramentas_ia.avaliacao_agentes())
