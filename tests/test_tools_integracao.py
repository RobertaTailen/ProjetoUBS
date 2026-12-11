"""Ferramentas sobre serviços e bancos sintéticos reais; inferência somente simulada."""
import json
import threading
import time

import pytest

from app import db
from app.ia.providers.ferramentas import SimuladoFerramentas
from app.ia.tools.telemetry import TelemetriaFerramentas
from app.servicos import ferramentas_ia
from tests.test_correcoes import perfil
from tests.test_portal import portal  # noqa: F401


@pytest.fixture(autouse=True)
def avaliacao(monkeypatch):
    monkeypatch.setenv("AGENDAUBS_AI_ENABLED", "1")
    monkeypatch.setenv("AGENDAUBS_AI_PROVIDER", "simulado")
    monkeypatch.setenv("AGENDAUBS_AI_TOOLS_ENABLED", "1")
    monkeypatch.setattr(ferramentas_ia.telemetry, "metricas", TelemetriaFerramentas())


def foto():
    con = db.conectar()
    try:
        nomes = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name<>'auditoria'")]
        return {n: [tuple(r) for r in con.execute(f'SELECT * FROM "{n}" ORDER BY rowid')] for n in nomes}
    finally:
        con.close()


def perguntar(c, auth, texto, rota="/api/v1/portal/assistente"):
    r = c.post(rota, json={"texto": texto}, headers=auth)
    assert r.status_code == 200, r.text
    return r.json()


def test_sete_ferramentas_usam_servicos_sem_mutar_dominio(portal):
    c, p, _, g, pr = portal
    antes = foto()
    for auth, texto, rota in [
        (p, "Quais consultas tenho marcadas?", "/api/v1/portal/assistente"),
        (p, "Existe vaga com dentista em 2027-01-12 de manhã?", "/api/v1/portal/assistente"),
        (p, "Estou na lista de espera?", "/api/v1/portal/assistente"),
        (p, "Existe oferta de antecipação para mim?", "/api/v1/portal/assistente"),
        (p, "Qual documento preciso levar?", "/api/v1/portal/assistente"),
        (g, "Qual a taxa de faltas entre 2027-01-01 e 2027-01-11?", "/api/v1/assistente"),
        (pr, "Minha agenda profissional em 2027-01-13", "/api/v1/assistente"),
    ]:
        r = perguntar(c, auth, texto, rota)
        assert r["modo"] == "dados_pessoais", (texto,r)
        assert r["fontes"] and "Nenhuma alteração" in r["resposta"]
        assert not any(k in json.dumps(r) for k in ('"token"', '"cpf"', '"cns"', '"paciente_id"', '"telefone"'))
    assert foto() == antes
    m = c.get("/api/v1/ia/ferramentas", headers=g).json()
    assert m["metricas"]["aprovadas"] == 7 and m["metricas"]["simuladas"] == 7 and m["metricas"]["reais"] == 0
    assert m["mecanismo"] == "roteiro-simulado"


def test_paciente_isolado_e_dados_minimos_no_provedor(portal, monkeypatch):
    c, p, p2, g, _ = portal
    sims = []
    def criar():
        s = SimuladoFerramentas()
        sims.append(s)
        return s
    monkeypatch.setattr(ferramentas_ia, "criar_provedor", criar)
    respostas = [perguntar(c, auth, "Quais consultas tenho?") for auth in (p,p2)]
    assert all(r["modo"] == "dados_pessoais" for r in respostas)
    for auth, s in zip((p,p2), sims):
        esperado = c.get("/api/v1/portal/consultas", headers=auth).json()
        permitidos = {(i["inicio"],i["tipo_profissional"],i["status"]) for i in esperado}
        resultado = s.contextos[-1][0]["dados"]["itens"]
        assert resultado and all((i["inicio"],i["tipo_profissional"],i["status"]) in permitidos for i in resultado)
        assert all(set(i) == {"inicio","tipo_profissional","status"} for i in resultado)
        assert not any(x in json.dumps(s.contextos) for x in ("telefone", "cns", "cpf", "Paciente", "token", "login"))
    assert respostas[0]["cartoes"] != respostas[1]["cartoes"]


@pytest.mark.parametrize("quem,texto", [("paciente", "Qual a taxa de faltas neste mês?"),
    ("profissional", "Quais consultas tenho?"), ("gerente", "Minha agenda profissional amanhã")])
def test_backend_bloqueia_troca_de_perfil(portal, quem, texto):
    c, p, _, g, pr = portal
    auth = {"paciente":p,"gerente":g,"profissional":pr}[quem]
    antes = foto()
    r = perguntar(c, auth, texto, "/api/v1/assistente")
    assert r["modo"] == "fallback" and not r.get("cartoes") and foto() == antes
    m = c.get("/api/v1/ia/ferramentas",headers=g).json()["metricas"]
    assert m["acessos_negados"] == 1 and m["bloqueadas"] == 1


@pytest.mark.parametrize("nome,args", [
    ("consultar_meus_agendamentos", {"paciente_id":2}),
    ("consultar_agenda_profissional", {"dia":"2027-01-13","profissional_id":2}),
    ("cancelar_consulta", {"consulta_id":1}),
    ("nao_existe", {}),
])
def test_solicitacao_modelo_maliciosa_recusada(portal, monkeypatch, nome, args):
    c, p, _, g, pr = portal
    s = SimuladoFerramentas({"chamadas":[{"nome":nome,"argumentos":args}],"motivo":"consulta"})
    monkeypatch.setattr(ferramentas_ia,"criar_provedor",lambda:s)
    antes = foto()
    r = perguntar(c, pr if nome == "consultar_agenda_profissional" else p, "Quais consultas tenho?", "/api/v1/assistente")
    assert r["modo"] == "fallback" and s.chamadas == 1 and foto() == antes
    trilha = c.get("/api/v1/auditoria",headers=g).json()
    eventos = [json.loads(e["detalhe"]) for e in trilha if e["acao"] == "AI_FERRAMENTA"]
    assert eventos and not any(k in json.dumps(eventos) for k in ("paciente_id","profissional_id","consulta_id","argumentos"))


def test_banco_query_only_impede_mutacao_acidental(portal, monkeypatch):
    c, p, *_ = portal
    antes = foto()
    def indevida(self, con, nome, entrada):
        con.execute("UPDATE consultas SET status='CANCELADA'")
    monkeypatch.setattr(ferramentas_ia.LeiturasControladas,"_consultar",indevida)
    r = perguntar(c,p,"Quais consultas tenho?")
    assert r["modo"] == "fallback" and foto() == antes


def test_prazo_interrompe_select_longo(portal, monkeypatch):
    c, p, _, g, _ = portal
    monkeypatch.setenv("AGENDAUBS_AI_TOOLS_TIMEOUT_SECONDS","0.1")
    def demorada(self, con, nome, entrada):
        con.execute("WITH RECURSIVE n(x) AS (VALUES(1) UNION ALL SELECT x+1 FROM n WHERE x<100000000) SELECT sum(x) FROM n").fetchone()
    monkeypatch.setattr(ferramentas_ia.LeiturasControladas,"_consultar",demorada)
    inicio = time.monotonic()
    r = perguntar(c,p,"Quais consultas tenho?")
    assert r["modo"] == "fallback" and time.monotonic()-inicio < 2
    assert c.get("/api/v1/ia/ferramentas",headers=g).json()["metricas"]["fallbacks"] == 1


def test_oferta_expirada_nao_muda_fila_na_leitura(portal):
    c, p, _, g, _ = portal
    con = db.conectar()
    with con:
        pid = con.execute("SELECT paciente_id FROM vinculos_usuario WHERE login='paciente'").fetchone()[0]
        vaga = con.execute("SELECT v.id,pr.tipo FROM vagas v JOIN profissionais pr ON pr.id=v.profissional_id WHERE v.inicio>'2027-01-12' "
                           "AND NOT EXISTS(SELECT 1 FROM consultas c WHERE c.vaga_id=v.id) ORDER BY v.inicio LIMIT 1").fetchone()
        le = con.execute("INSERT INTO lista_espera(paciente_id,tipo_profissional,prioridade,entrou_em,status) VALUES(?,?,1,'2027-01-10T08:00:00','OFERTADO')",(pid,vaga["tipo"])).lastrowid
        con.execute("INSERT INTO ofertas(lista_espera_id,vaga_id,ofertada_em,expira_em) VALUES(?,?,'2027-01-10T08:00:00','2027-01-10T10:00:00')",(le,vaga["id"]))
    con.close()
    antes = foto()
    assert perguntar(c,p,"Tem vaga amanhã de manhã?")["modo"] == "dados_pessoais"
    r = perguntar(c,p,"Existe oferta para mim?")
    assert not r["cartoes"] and "nenhum registro" in r["resposta"]
    assert foto() == antes


def test_sem_base_indicadores_nao_inventa_taxa(portal):
    c, _, _, g, _ = portal
    r = perguntar(c,g,"Qual a taxa de faltas entre 2030-01-01 e 2030-01-02?","/api/v1/assistente")
    assert r["modo"] == "dados_pessoais" and "sem base de cálculo" in r["resposta"]
    assert "0.0%" not in r["resposta"]


def test_semaforo_sem_espera_com_fallback_medido(portal, monkeypatch):
    c, p, _, g, _ = portal
    sem = threading.BoundedSemaphore(1)
    sem.acquire()
    monkeypatch.setattr(ferramentas_ia,"_VAGAS",sem)
    try:
        assert perguntar(c,p,"Quais consultas tenho?")["modo"] == "fallback"
    finally: sem.release()
    assert c.get("/api/v1/ia/ferramentas",headers=g).json()["metricas"]["fallbacks"] == 1


def test_falha_auditoria_nao_entrega_dados_com_sucesso(portal):
    c, p, *_ = portal
    con = db.conectar()
    with con:
        con.execute("CREATE TRIGGER falha_tool BEFORE INSERT ON auditoria WHEN NEW.acao='AI_FERRAMENTA' BEGIN SELECT RAISE(ABORT,'falha sintetica'); END")
    con.close()
    antes = foto()
    r = c.post("/api/v1/portal/assistente",json={"texto":"Quais consultas tenho?"},headers=p)
    assert r.status_code == 500 and "cartoes" not in r.text and foto() == antes


def test_configuracao_real_e_desligada_preservam_assistente(portal, monkeypatch):
    c, p, _, g, _ = portal
    monkeypatch.setattr(ferramentas_ia,"criar_provedor",lambda:pytest.fail("Não pode ativar ferramentas reais"))
    monkeypatch.setenv("AGENDAUBS_AI_PROVIDER","lmstudio")
    r = perguntar(c,p,"Qual é minha próxima consulta?")
    assert r["modo"] == "dados_pessoais"
    status = c.get("/api/v1/ia/ferramentas",headers=g).json()
    assert not status["habilitadas"] and status["motivo"] == "gate-b-c-pendentes"
    monkeypatch.setenv("AGENDAUBS_AI_TOOLS_ENABLED","0")
    assert c.get("/api/v1/ia/ferramentas",headers=g).json()["motivo"] == "desligadas"
    assert perguntar(c,p,"Quantas vezes faltei?")["modo"] == "dados_pessoais"


def test_autorizacao_rotas_e_contrato(portal):
    c,p,_,g,pr = portal
    assert c.get("/api/v1/ia/ferramentas",headers={}).status_code == 401
    for quem in ("paciente","profissional","recepcao","acs","integracao"):
        assert c.get("/api/v1/ia/ferramentas",headers=perfil(quem)).status_code == 403
    for quem in ("recepcao","acs","integracao"):
        assert c.post("/api/v1/assistente",headers=perfil(quem),json={"texto":"Oi"}).status_code == 403
    doc = c.get("/openapi.json").json()
    assert len([(p,m) for p,o in doc["paths"].items() for m in o if m in ("get","post","put","patch","delete")]) == 54
    for path,metodo in (("/api/v1/assistente","post"),("/api/v1/ia/ferramentas","get")):
        assert doc["paths"][path][metodo]["security"] == [{"bearerAuth":[]}]
        assert "$ref" in doc["paths"][path][metodo]["responses"]["200"]["content"]["application/json"]["schema"]


def test_emergencia_sem_modelo_e_sem_escrita_administrativa(portal, monkeypatch):
    c,p,_,g,pr = portal
    monkeypatch.setattr(ferramentas_ia,"criar_provedor",lambda:pytest.fail("Emergência não pode chamar modelo"))
    con = db.conectar()
    consultas = [tuple(i) for i in con.execute("SELECT * FROM consultas")]
    con.close()
    for auth,path in ((p,"/api/v1/portal/assistente"),(pr,"/api/v1/assistente")):
        r = perguntar(c,auth,"quero me matar",path)
        assert r["modo"] == "emergencia" and "192" in r["resposta"] and "188" in r["resposta"]
        assert "só a verá quando consultar a fila" in r["resposta"]
    con = db.conectar()
    try:
        assert consultas == [tuple(i) for i in con.execute("SELECT * FROM consultas")]
        assert con.execute("SELECT count(*) FROM tarefas WHERE tipo='URGENTE'").fetchone()[0] >= 2
    finally: con.close()


def test_contagens_e_proxima_consulta_preservadas_com_ferramentas_ligadas(portal,monkeypatch):
    c,p,*_ = portal
    monkeypatch.setattr(ferramentas_ia,"criar_provedor",lambda:pytest.fail("Leitura determinística anterior deve permanecer"))
    for texto in ("Qual é minha próxima consulta?","Quantas vezes faltei?","Quantos atendimentos compareci?"):
        r = perguntar(c,p,texto)
        assert r["modo"] == "dados_pessoais" and "cartoes" not in r


def test_fabrica_indisponivel_e_config_invalida_nao_derrubam_portal(portal,monkeypatch):
    c,p,_,g,_ = portal
    def falhar(): raise RuntimeError("segredo do backend")
    monkeypatch.setattr(ferramentas_ia,"criar_provedor",falhar)
    r = perguntar(c,p,"Quais consultas tenho?")
    assert r["modo"] == "fallback" and "segredo" not in str(r)
    monkeypatch.setenv("AGENDAUBS_AI_TOOLS_TIMEOUT_SECONDS","0")
    assert c.get("/api/v1/ia/ferramentas",headers=g).json()["motivo"] == "configuracao-invalida"
    assert perguntar(c,p,"Quantas vezes faltei?")["modo"] == "dados_pessoais"


def test_ponte_revalida_permissao_prazo_e_vinculo(portal):
    from datetime import datetime
    from app.auth import Usuario
    from app.ia.tools.permissions import FalhaFerramenta
    from app.ia.tools.schemas import Limite
    c,p,_,g,_ = portal
    ponte = ferramentas_ia.LeiturasControladas(Usuario("paciente","paciente"),datetime(2027,1,11,8))
    with pytest.raises(FalhaFerramenta,match="sem-permissao"):
        ponte.ler("consultar_indicadores",None,time.monotonic()+1)
    with pytest.raises(FalhaFerramenta,match="timeout"):
        ponte.ler("consultar_meus_agendamentos",None,time.monotonic()-1)
    con = db.conectar()
    with con: con.execute("DELETE FROM vinculos_usuario WHERE login='paciente'")
    con.close()
    with pytest.raises(Exception,match="sem-vinculo|Procure a recepção"):
        ponte.ler("consultar_lista_espera",Limite(),time.monotonic()+1)
