"""AU-01: sucesso só pode ser respondido depois que a transação foi gravada.

Usa um servidor Uvicorn real (a ordem entre COMMIT e envio da resposta importa),
bancos temporários com dados sintéticos e conexões SQLite independentes para
provocar bloqueios e conferir o que de fato foi persistido.
"""
import logging
import shutil
import sqlite3
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
from datetime import datetime

import httpx
import pytest
import uvicorn

from app import auth, db
from app.main import app, relogio
from app.seed import popular

AGORA = datetime(2027, 1, 11, 8, 0)   # segunda-feira, igual ao restante da suíte
API = "/api/v1"
ESPERA_CURTA_MS = 300                 # só nos testes; a aplicação mantém o padrão de 5 s
PERFIS = {"gerente": "gerente", "recepcao": "recepcao", "integracao": "integracao", "paciente": "paciente"}


# ---------------------------------------------------------------- bancos e servidor

def _um(con, sql, *args):
    linha = con.execute(sql, args).fetchone()
    assert linha is not None, sql
    return linha[0]


def _vaga_livre(con, tipo, depois_de="2027-01-12", pular=0):
    return _um(con, """SELECT v.id FROM vagas v JOIN profissionais p ON p.id = v.profissional_id
                        WHERE p.tipo = ? AND v.inicio > ?
                          AND NOT EXISTS (SELECT 1 FROM consultas c WHERE c.vaga_id = v.id)
                          AND NOT EXISTS (SELECT 1 FROM ofertas o WHERE o.vaga_id = v.id)
                        ORDER BY v.inicio LIMIT 1 OFFSET ?""", tipo, depois_de, pular)


@pytest.fixture(scope="module")
def modelos(tmp_path_factory):
    """Um banco povoado e um vazio, criados uma vez e copiados para cada teste."""
    pasta = tmp_path_factory.mktemp("persistencia")
    cheio, vazio = pasta / "cheio.db", pasta / "vazio.db"
    db.inicializar(str(vazio))
    db.inicializar(str(cheio))
    with closing(db.conectar(str(cheio))) as con, con:
        popular(con, AGORA)
        # Oferta pendente para a paciente do portal (o seed só oferta para outro paciente).
        vaga = _vaga_livre(con, "enfermeiro", pular=2)
        espera = con.execute(
            "INSERT INTO lista_espera (paciente_id, tipo_profissional, prioridade, entrou_em, status) "
            "VALUES (1,'enfermeiro',1,'2027-01-10T08:00:00','OFERTADO')").lastrowid
        con.execute("INSERT INTO ofertas (lista_espera_id, vaga_id, ofertada_em, expira_em) VALUES (?,?,?,?)",
                    (espera, vaga, "2027-01-11T07:00:00", "2027-01-11T20:00:00"))
    return {"cheio": cheio, "vazio": vazio}


@pytest.fixture
def banco(modelos, tmp_path, monkeypatch):
    caminho = tmp_path / "teste.db"
    shutil.copy(modelos["cheio"], caminho)
    monkeypatch.setenv("AGENDAUBS_DB", str(caminho))
    monkeypatch.setenv("AGENDAUBS_AUTO_SEED", "0")
    monkeypatch.setenv("AGENDAUBS_WORKER", "0")
    return caminho


@pytest.fixture
def cli(banco):
    app.dependency_overrides[relogio] = lambda: AGORA
    servidor = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=0, log_config=None, lifespan="on"))
    fio = threading.Thread(target=servidor.run, daemon=True)
    fio.start()
    limite = time.monotonic() + 30
    while not servidor.started:
        assert fio.is_alive() and time.monotonic() < limite, "servidor de teste não subiu"
        time.sleep(0.02)
    porta = servidor.servers[0].sockets[0].getsockname()[1]
    try:
        with httpx.Client(base_url=f"http://127.0.0.1:{porta}", timeout=30, trust_env=False) as cliente:
            yield cliente
    finally:
        servidor.should_exit = True
        fio.join(10)
        app.dependency_overrides.clear()


@pytest.fixture
def espera_curta(monkeypatch):
    original = db.conectar

    def conectar(caminho=None):
        con = original(caminho)
        con.execute(f"PRAGMA busy_timeout = {ESPERA_CURTA_MS}")
        return con
    monkeypatch.setattr(db, "conectar", conectar)


@contextmanager
def trava(caminho, tipo):
    """'leitura' deixa a transação começar e impede o COMMIT; 'escrita' impede o BEGIN."""
    con = sqlite3.connect(caminho, isolation_level=None, check_same_thread=False)
    try:
        if tipo == "leitura":
            con.execute("BEGIN")
            con.execute("SELECT COUNT(*) FROM sqlite_master").fetchall()
        else:
            con.execute("BEGIN IMMEDIATE")
        yield con
    finally:
        if con.in_transaction:
            con.execute("ROLLBACK")
        con.close()


def fotografia(caminho):
    """Conteúdo de todas as tabelas, lido por uma conexão independente."""
    with closing(sqlite3.connect(caminho)) as con:
        tabelas = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        return {t: con.execute(f"SELECT * FROM {t} ORDER BY rowid").fetchall() for t in tabelas}


# ---------------------------------------------------------------- um cenário por rota de escrita

def _ids(caminho):
    with closing(sqlite3.connect(caminho)) as con:
        ids = {
            "propria": _um(con, "SELECT c.id FROM consultas c JOIN vagas v ON v.id=c.vaga_id "
                                "WHERE c.paciente_id=1 AND c.status='AGENDADA' AND v.inicio > ?", AGORA.isoformat()),
            "cancelavel": _um(con, "SELECT c.id FROM consultas c JOIN vagas v ON v.id=c.vaga_id "
                                   "WHERE c.paciente_id=2 AND c.status='AGENDADA' AND v.inicio > ?", AGORA.isoformat()),
            "em_atendimento": _um(con, "SELECT c.id FROM consultas c JOIN vagas v ON v.id=c.vaga_id "
                                       "WHERE c.token LIKE 'hoje-%' AND v.inicio < ?", AGORA.isoformat()),
            "oferta": _um(con, "SELECT o.id FROM ofertas o JOIN lista_espera le ON le.id=o.lista_espera_id "
                               "WHERE o.status='PENDENTE' AND le.paciente_id<>1"),
            "oferta_propria": _um(con, "SELECT o.id FROM ofertas o JOIN lista_espera le ON le.id=o.lista_espera_id "
                                       "WHERE o.status='PENDENTE' AND le.paciente_id=1"),
            "tarefa": _um(con, "SELECT id FROM tarefas WHERE status='ABERTA' AND tipo='LIGAR'"),
            "vaga_dentista": _vaga_livre(con, "dentista"),
            "vaga_medico": _vaga_livre(con, "medico"),
        }
        ids["token"] = _um(con, "SELECT token FROM consultas WHERE id=?", ids["propria"])
    return ids


# nome: (rota no OpenAPI, perfil, status normal, caminho, corpo)
CENARIOS = {
    "login": ("/auth/login", None, 200, lambda i: "/auth/login",
              lambda i: {"login": "recepcao", "senha": "recepcao123"}),
    "login-recusado": ("/auth/login", None, 401, lambda i: "/auth/login",
                       lambda i: {"login": "recepcao", "senha": "errada-123"}),
    "paciente": ("/pacientes", "recepcao", 201, lambda i: "/pacientes",
                 lambda i: {"cns": "800000000000001", "nome": "Pessoa Sintética", "telefone": "11988880001"}),
    "profissional": ("/profissionais", "gerente", 201, lambda i: "/profissionais",
                     lambda i: {"nome": "Profissional Sintético", "tipo": "medico"}),
    "agenda": ("/agendas", "gerente", 201, lambda i: "/agendas",
               lambda i: {"profissional_id": 1, "data": "2027-02-01", "inicio": "08:00", "fim": "09:00"}),
    "consulta": ("/consultas", "recepcao", 201, lambda i: "/consultas",
                 lambda i: {"vaga_id": i["vaga_dentista"], "paciente_id": 30}),
    "cancelamento": ("/consultas/{consulta_id}/cancelamento", "recepcao", 200,
                     lambda i: f"/consultas/{i['cancelavel']}/cancelamento", lambda i: None),
    "presenca": ("/consultas/{consulta_id}/presenca", "recepcao", 200,
                 lambda i: f"/consultas/{i['em_atendimento']}/presenca", lambda i: {"compareceu": True}),
    "link-paciente": ("/confirmacoes/{token}", None, 200, lambda i: f"/confirmacoes/{i['token']}",
                      lambda i: {"acao": "confirmar"}),
    "lista-espera": ("/lista-espera", "recepcao", 201, lambda i: "/lista-espera",
                     lambda i: {"paciente_id": 30, "tipo_profissional": "dentista"}),
    "aceite": ("/ofertas/{oferta_id}/aceite", "recepcao", 201, lambda i: f"/ofertas/{i['oferta']}/aceite",
               lambda i: None),
    "recusa": ("/ofertas/{oferta_id}/recusa", "recepcao", 200, lambda i: f"/ofertas/{i['oferta']}/recusa",
               lambda i: None),
    "lembretes": ("/jobs/lembretes", "gerente", 200, lambda i: "/jobs/lembretes", lambda i: None),
    "mensagem": ("/mensagens/recebidas", "integracao", 200, lambda i: "/mensagens/recebidas",
                 lambda i: {"telefone": "11999900001", "texto": "Confirmo!"}),
    "tarefa": ("/tarefas/{tarefa_id}/conclusao", "recepcao", 200, lambda i: f"/tarefas/{i['tarefa']}/conclusao",
               lambda i: {"resultado": "nao_atendeu"}),
    "carga-teste": ("/demo/seed", "gerente", 200, lambda i: "/demo/seed", lambda i: None),
    "portal-agendar": ("/portal/consultas", "paciente", 201, lambda i: "/portal/consultas",
                       lambda i: {"vaga_id": i["vaga_dentista"]}),
    "portal-acao": ("/portal/consultas/{cid}/acao", "paciente", 200,
                    lambda i: f"/portal/consultas/{i['propria']}/acao", lambda i: {"acao": "confirmar"}),
    "portal-remarcar": ("/portal/consultas/{cid}/remarcacao", "paciente", 200,
                        lambda i: f"/portal/consultas/{i['propria']}/remarcacao",
                        lambda i: {"vaga_id": i["vaga_medico"]}),
    "equipe-remarcar": ("/consultas/{cid}/remarcacao", "recepcao", 200,
                        lambda i: f"/consultas/{i['propria']}/remarcacao", lambda i: {"vaga_id": i["vaga_medico"]}),
    "portal-lista": ("/portal/lista-espera", "paciente", 201, lambda i: "/portal/lista-espera",
                     lambda i: {"tipo_profissional": "dentista"}),
    "portal-oferta": ("/portal/ofertas/{oid}/{acao}", "paciente", 200,
                      lambda i: f"/portal/ofertas/{i['oferta_propria']}/recusa", lambda i: None),
    "assistente-ferramentas": ("/assistente", "paciente", 200, lambda i: "/assistente",
                              lambda i: {"texto": "Quais consultas tenho?"}),
}


@pytest.fixture
def cenario(request, modelos, banco, monkeypatch):
    """Deve ser pedido antes de `cli`, porque pode trocar o banco por um vazio."""
    nome = request.param
    if nome == "assistente-ferramentas":
        # Leitura de domínio com auditoria técnica: também deve falhar se o COMMIT não persistir.
        monkeypatch.setenv("AGENDAUBS_AI_ENABLED", "1")
        monkeypatch.setenv("AGENDAUBS_AI_PROVIDER", "simulado")
        monkeypatch.setenv("AGENDAUBS_AI_TOOLS_ENABLED", "1")
    rota, perfil, status, caminho, corpo = CENARIOS[nome]
    if nome == "carga-teste":
        shutil.copy(modelos["vazio"], banco)
        ids = {}
    else:
        ids = _ids(banco)
    return {"url": API + caminho(ids), "perfil": perfil, "status": status, "corpo": corpo(ids), "ids": ids}


def cabecalhos(perfil):
    return {"Authorization": f"Bearer {auth.emitir_token(perfil, PERFIS[perfil])[0]}"} if perfil else {}


def enviar(cli, c, extra=None):
    return cli.post(c["url"], json=c["corpo"], headers={**cabecalhos(c["perfil"]), **(extra or {})})


def conferir_problema(r, status):
    assert r.status_code == status, f"esperado {status}, veio {r.status_code}: {r.text[:300]}"
    assert r.headers["content-type"].startswith("application/problem+json")
    assert r.json()["status"] == status
    texto = r.text.lower()
    for vazamento in ("sqlite", "locked", "traceback", "operationalerror", "disk i/o"):
        assert vazamento not in texto


def todos(f):
    return pytest.mark.parametrize("cenario", list(CENARIOS), indirect=True)(f)


# ---------------------------------------------------------------- testes

def test_pt00_ha_cenario_para_toda_rota_de_escrita():
    escritas = {(m, p) for p, ops in app.openapi()["paths"].items() for m in ops if m != "get"}
    assert {m for m, _ in escritas} == {"post"}
    cobertas = {API + c[0] for c in CENARIOS.values()} | {API + "/portal/assistente"}  # o assistente só lê
    assert {p for _, p in escritas} == cobertas


@todos
def test_pt01_escrita_normal_responde_e_persiste(cenario, cli, banco):
    antes = fotografia(banco)
    r = enviar(cli, cenario)
    assert r.status_code == cenario["status"], r.text
    assert fotografia(banco) != antes


@todos
def test_pt02_commit_bloqueado_nao_vira_sucesso(cenario, espera_curta, cli, banco):
    antes = fotografia(banco)
    with trava(banco, "leitura"):
        r = enviar(cli, cenario)
        time.sleep(4 * ESPERA_CURTA_MS / 1000)   # mantém a trava além da espera do SQLite
    conferir_problema(r, 503)
    assert int(r.headers["retry-after"]) > 0
    assert fotografia(banco) == antes


@todos
def test_pt03_outro_escritor_gera_503(cenario, espera_curta, cli, banco):
    antes = fotografia(banco)
    with trava(banco, "escrita"):
        r = enviar(cli, cenario)
    conferir_problema(r, 503)
    assert fotografia(banco) == antes


@pytest.mark.parametrize("cenario", ["consulta", "mensagem", "link-paciente"], indirect=True)
def test_pt04_falha_no_commit_nao_retorna_sucesso(cenario, cli, banco, monkeypatch):
    class SemCommit(sqlite3.Connection):
        def commit(self):
            raise sqlite3.OperationalError("disk I/O error")

    def conectar(caminho=None):
        con = sqlite3.connect(caminho or db.caminho_banco(), check_same_thread=False, factory=SemCommit)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys = ON")
        return con
    antes = fotografia(banco)
    monkeypatch.setattr(db, "conectar", conectar)
    r = enviar(cli, cenario)
    conferir_problema(r, 500)
    assert fotografia(banco) == antes


@pytest.mark.parametrize("cenario", ["consulta", "cancelamento", "equipe-remarcar", "mensagem"], indirect=True)
def test_pt05_falha_no_meio_da_transacao_nao_deixa_dados_parciais(cenario, cli, banco):
    with closing(sqlite3.connect(banco)) as con, con:   # a auditoria é a última gravação de cada operação
        con.execute("CREATE TRIGGER falha_sintetica BEFORE INSERT ON auditoria "
                    "WHEN NEW.acao IN ('AGENDAR','CANCELAR','MENSAGEM_RECEBIDA') "
                    "BEGIN SELECT RAISE(ABORT, 'falha sintetica'); END")
    antes = fotografia(banco)
    r = enviar(cli, cenario)
    assert r.status_code >= 500, r.text
    assert fotografia(banco) == antes


@pytest.mark.parametrize("cenario", ["consulta"], indirect=True)
def test_pt06_volta_a_funcionar_e_repeticao_idempotente_nao_duplica(cenario, espera_curta, cli, banco):
    chave = {"Idempotency-Key": "chave-sintetica-1"}

    def total():
        with closing(sqlite3.connect(banco)) as con:
            return con.execute("SELECT COUNT(*) FROM consultas WHERE vaga_id=?",
                               (cenario["corpo"]["vaga_id"],)).fetchone()[0]
    with trava(banco, "leitura"):
        r = enviar(cli, cenario, chave)
        time.sleep(4 * ESPERA_CURTA_MS / 1000)
    assert r.status_code == 503, r.text
    assert total() == 0
    primeira = enviar(cli, cenario, chave)
    assert primeira.status_code == 201 and total() == 1
    repetida = enviar(cli, cenario, chave)
    assert repetida.status_code == 200 and repetida.json()["id"] == primeira.json()["id"] and total() == 1


@pytest.mark.parametrize("cenario", ["consulta"], indirect=True)
def test_pt07_bloqueio_curto_e_aguardado_antes_de_responder(cenario, cli, banco):
    """Com a espera padrão (5 s), a resposta só sai depois que o COMMIT passa."""
    pronta, soltar = threading.Event(), threading.Event()

    def segurar():
        with trava(banco, "leitura"):
            pronta.set()
            soltar.wait(1.5)
    fio = threading.Thread(target=segurar)
    fio.start()
    assert pronta.wait(5)
    inicio = time.monotonic()
    r = enviar(cli, cenario)
    duracao = time.monotonic() - inicio
    soltar.set()
    fio.join()
    assert r.status_code == 201, r.text
    assert duracao >= 1.2, f"respondeu em {duracao:.2f}s, antes de o COMMIT ser possível"
    with closing(sqlite3.connect(banco)) as con:
        assert con.execute("SELECT status FROM consultas WHERE id=?", (r.json()["id"],)).fetchone() == ("AGENDADA",)


@pytest.mark.parametrize("cenario", ["consulta"], indirect=True)
def test_pt08_disputa_pela_mesma_vaga(cenario, cli, banco):
    vaga = cenario["corpo"]["vaga_id"]
    token = cabecalhos("recepcao")
    with ThreadPoolExecutor(12) as pool:
        respostas = list(pool.map(
            lambda p: cli.post(f"{API}/consultas", json={"vaga_id": vaga, "paciente_id": p}, headers=token),
            range(5, 17)))
    assert sorted(r.status_code for r in respostas) == [201] + [409] * 11
    with closing(sqlite3.connect(banco)) as con:
        ativas = con.execute("SELECT id FROM consultas WHERE vaga_id=? AND status IN ('AGENDADA','CONFIRMADA')",
                             (vaga,)).fetchall()
    assert ativas == [(next(r for r in respostas if r.status_code == 201).json()["id"],)]


@pytest.mark.parametrize("cenario", ["consulta"], indirect=True)
def test_pt09_escritas_simultaneas_em_vagas_diferentes_persistem(cenario, cli, banco):
    with closing(sqlite3.connect(banco)) as con:
        vagas = [_vaga_livre(con, "dentista", pular=n) for n in range(10)]
    token = cabecalhos("recepcao")
    with ThreadPoolExecutor(10) as pool:
        respostas = list(pool.map(
            lambda par: cli.post(f"{API}/consultas", json={"vaga_id": par[0], "paciente_id": par[1]}, headers=token),
            zip(vagas, range(20, 30))))
    assert [r.status_code for r in respostas] == [201] * 10, [r.text for r in respostas if r.status_code != 201]
    with closing(sqlite3.connect(banco)) as con:
        for r, vaga in zip(respostas, vagas):
            assert con.execute("SELECT vaga_id FROM consultas WHERE id=?", (r.json()["id"],)).fetchone() == (vaga,)


@pytest.mark.parametrize("cenario", ["link-paciente"], indirect=True)
def test_pt10_erro_e_registrado_sem_expor_o_token(cenario, espera_curta, cli, banco, caplog):
    with caplog.at_level(logging.ERROR, logger="agendaubs"), trava(banco, "escrita"):
        r = enviar(cli, cenario)
    assert r.status_code == 503, r.text
    registros = [rec for rec in caplog.records if rec.name == "agendaubs" and rec.levelno >= logging.ERROR]
    assert registros, "a falha de gravação não foi registrada no log"
    texto = "\n".join(logging.Formatter().format(rec) for rec in registros)
    assert "/confirmacoes/{token}" in texto
    assert cenario["ids"]["token"] not in texto


def test_pt11_leitura_com_banco_ocupado_responde_503(espera_curta, cli, banco):
    with trava(banco, "escrita") as con:
        con.execute("ROLLBACK")
        con.execute("BEGIN EXCLUSIVE")
        r = cli.get(f"{API}/profissionais", headers=cabecalhos("recepcao"))
    conferir_problema(r, 503)
