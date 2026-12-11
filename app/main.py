"""EloSaúde — API REST (FastAPI).

Rode com:  uvicorn app.main:app --reload
Docs:      http://localhost:8000/docs  (OpenAPI gerado automaticamente)
"""
import hashlib
import json
import logging
import os
import re
import secrets
import sqlite3
import threading
import uuid
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from fastapi import Depends, FastAPI, Header, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import db, emergencia, guarda, ia, regras as R
from .auth import (Usuario, confere_senha, credencial_publica_recusada, emitir_token, exige, hash_senha,
                   modo_demo, usuario_atual)
from .schemas import (AgendaIn, ConclusaoTarefaIn, ConsultaIn, ListaEsperaIn, LoginIn, MensagemRecebidaIn,
                      PacienteIn, PresencaIn, ProfissionalIn, RespostaLembreteIn)

log = logging.getLogger("agendaubs")
STATIC = Path(__file__).parent / "static"
FUSO = ZoneInfo("America/Sao_Paulo")


# ---------------------------------------------------------------- infraestrutura

def relogio() -> datetime:
    """Hora local da UBS. Os testes substituem esta dependência."""
    return datetime.now(FUSO).replace(tzinfo=None, microsecond=0)


def get_db(request: Request):
    con = db.conectar()
    try:
        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            con.execute("BEGIN IMMEDIATE")
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


# AU-01: scope="function" encerra a dependência (COMMIT ou ROLLBACK) ANTES de a resposta ser
# enviada. No escopo padrão ("request") o COMMIT acontecia depois do envio, e uma falha nele
# deixava o cliente com um "sucesso" que não existia no banco. Toda rota deve usar BANCO.
BANCO = Depends(get_db, scope="function")


def get_db_sem_trava():
    """Como get_db, mas sem reservar a escrita na entrada: a rota decide quando abrir a transação."""
    con = db.conectar()
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


BANCO_SEM_TRAVA = Depends(get_db_sem_trava, scope="function")


def ator_de(*perfis: str):
    """Dependência que exige um dos perfis e devolve o ator para a auditoria (RF-060)."""
    dep = exige(*perfis)

    def _ator(usuario: Usuario = Depends(dep)) -> str:
        return usuario.ator
    return _ator


EQUIPE = ("recepcao", "gerente")
ATOR_EQUIPE, ATOR_GERENTE = ator_de(*EQUIPE), ator_de("gerente")
ATOR_JOB = ator_de("gerente", "integracao")
ATOR_CANAL = ator_de("gerente", "integracao")  # o provedor de WhatsApp chama com o perfil integracao
SO_EQUIPE, SO_GERENTE, GERENTE_OU_ACS = exige(*EQUIPE), exige("gerente"), exige("gerente", "acs")


class ErroNegocio(Exception):
    """Vira uma resposta application/problem+json (RFC 9457) — RNF-INT-01."""

    def __init__(self, status: int, tipo: str, titulo: str, detalhe: str, cabecalhos: dict | None = None):
        self.status, self.tipo, self.titulo, self.detalhe = status, tipo, titulo, detalhe
        self.cabecalhos = cabecalhos or {}


def problema(status: int, tipo: str, titulo: str, detalhe, instancia: str) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        media_type="application/problem+json",
        content={"type": f"/problemas/{tipo}", "title": titulo, "status": status,
                 "detail": detalhe, "instance": instancia},
    )


@asynccontextmanager
async def ciclo_de_vida(app: FastAPI):
    import asyncio
    from .auth import _segredo
    _segredo()
    if not log.handlers:    # AU-22: sem isto os registros INFO da aplicação não apareciam
        saida = logging.StreamHandler()
        saida.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
        log.addHandler(saida)
        log.setLevel(logging.INFO)
    db.inicializar()
    if os.getenv("AGENDAUBS_AUTO_SEED", "1") != "0" and modo_demo():
        from contextlib import closing
        with closing(db.conectar()) as con, con:
            con.execute("BEGIN IMMEDIATE")
            possui_dados = con.execute(
                """SELECT EXISTS(SELECT 1 FROM pacientes)
                          OR EXISTS(SELECT 1 FROM profissionais)
                          OR EXISTS(SELECT 1 FROM vagas)
                          OR EXISTS(SELECT 1 FROM consultas)
                          OR EXISTS(SELECT 1 FROM auditoria)"""
            ).fetchone()[0]
            if not possui_dados:
                from .seed import popular
                popular(con, relogio())
                log.info("Base local de testes carregada automaticamente")
    async def loop():
        while True:
            await asyncio.sleep(300)
            def executar():
                from contextlib import closing
                with closing(db.conectar()) as con, con:
                    con.execute("BEGIN IMMEDIATE")
                    processar_lembretes(con, relogio(), "worker")
            try:
                await asyncio.to_thread(executar)
            except Exception:
                log.exception("Falha no processamento simulado")
    tarefa = asyncio.create_task(loop()) if os.getenv("AGENDAUBS_WORKER", "0") == "1" else None
    try:
        yield
    finally:
        if tarefa:
            tarefa.cancel()
            try:
                await tarefa
            except asyncio.CancelledError:
                pass


app = FastAPI(
    title="EloSaúde API",
    version="2.0.0",
    description="Agendamento com lembretes, confirmação e lista de espera para reduzir faltas na UBS. "
                "Ambiente local de testes com dados fictícios. Não homologado para atendimento real.",
    lifespan=ciclo_de_vida,
)


@app.exception_handler(ErroNegocio)
async def _erro_negocio(request: Request, exc: ErroNegocio):
    resposta = problema(exc.status, exc.tipo, exc.titulo, exc.detalhe, request.url.path)
    resposta.headers.update(exc.cabecalhos)
    return resposta


@app.exception_handler(RequestValidationError)
async def _erro_validacao(request: Request, exc: RequestValidationError):
    detalhes = [f"{'.'.join(str(p) for p in e['loc'][1:])}: {e['msg']}" for e in exc.errors()]
    return problema(422, "dados-invalidos", "Dados inválidos", "; ".join(detalhes), request.url.path)


@app.exception_handler(sqlite3.Error)
async def _erro_banco(request: Request, exc: sqlite3.Error):
    """AU-01: a transação não foi gravada; responde falha sem expor detalhes internos."""
    codigo = getattr(exc, "sqlite_errorcode", None)
    ocupado = codigo is not None and codigo & 0xFF in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED)
    rota = getattr(request.scope.get("route"), "path", "?")  # molde, nunca o caminho: ele pode ter token
    log.error("Falha no banco em %s %s (%s)", request.method, rota,
              getattr(exc, "sqlite_errorname", type(exc).__name__), exc_info=exc)
    if ocupado:
        resposta = problema(503, "banco-indisponivel", "Serviço temporariamente indisponível",
                            "A operação não foi concluída. Tente novamente em instantes.", request.url.path)
        resposta.headers["Retry-After"] = "5"
        return resposta
    return problema(500, "falha-no-banco", "Falha ao acessar os dados",
                    "A operação não foi concluída.", request.url.path)


FORMATO_REQUEST_ID = re.compile(r"[A-Za-z0-9._-]{1,64}")
CABECALHOS_DE_PROTECAO = {"X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY",
                          "Referrer-Policy": "no-referrer"}
# 'unsafe-inline' porque as telas atuais usam script, estilo e onclick no próprio HTML.
POLITICA_DE_CONTEUDO = ("default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
                        "img-src 'self' data:; object-src 'none'; base-uri 'self'; frame-ancestors 'none'")


@app.middleware("http")
async def request_id(request: Request, call_next):
    """RNF-OBS-01: toda requisição carrega um X-Request-ID."""
    rid = request.headers.get("X-Request-ID", "")
    if not FORMATO_REQUEST_ID.fullmatch(rid):       # AU-22: não refletir conteúdo arbitrário
        rid = uuid.uuid4().hex
    resposta = await call_next(request)
    resposta.headers.update(CABECALHOS_DE_PROTECAO)
    if request.url.path not in ("/docs", "/redoc", "/docs/oauth2-redirect"):
        resposta.headers["Content-Security-Policy"] = POLITICA_DE_CONTEUDO
    resposta.headers["X-Request-ID"] = rid
    resposta.headers["Cache-Control"] = "no-store"  # dado de saúde não vai para cache
    rota = getattr(request.scope.get("route"), "path", "(estático)")    # o molde: o caminho pode ter token
    log.info("%s %s %s rid=%s", request.method, rota, resposta.status_code, rid)
    return resposta


# ---------------------------------------------------------------- utilitários

def iso(d: datetime) -> str:
    return d.isoformat(timespec="seconds")


def dt(s: str) -> datetime:
    return datetime.fromisoformat(s)


def auditar(con, agora, ator, acao, entidade, entidade_id, detalhe=""):
    """RF-060: trilha de auditoria (ator, ação, entidade, carimbo de tempo)."""
    con.execute(
        "INSERT INTO auditoria (quando, ator, acao, entidade, entidade_id, detalhe) VALUES (?,?,?,?,?,?)",
        (iso(agora), ator, acao, entidade, entidade_id, detalhe),
    )


def auditar_leitura(con, agora, ator, paciente_id=None, origem="api"):
    """AU-14: leitura de cadastro fica registrada, sem o termo pesquisado."""
    auditar(con, agora, ator, "LER_CADASTRO", "paciente", paciente_id, f"origem={origem}")


def mascarar_telefone(tel: str) -> str:
    return f"({tel[:2]}) *****-{tel[-4:]}"


def obter(con, tabela: str, id_: int, nome: str):
    row = con.execute(f"SELECT * FROM {tabela} WHERE id = ?", (id_,)).fetchone()
    if row is None:
        raise ErroNegocio(404, f"{nome}-nao-encontrado", f"{nome.capitalize()} não encontrado",
                          f"Não existe {nome} com id {id_}.")
    return row


CONSULTA_SQL = """
SELECT c.*, v.inicio, v.fim, p.nome AS paciente, p.telefone, p.microarea,
       pr.nome AS profissional, pr.tipo AS tipo_profissional
  FROM consultas c
  JOIN vagas v ON v.id = c.vaga_id
  JOIN pacientes p ON p.id = c.paciente_id
  JOIN profissionais pr ON pr.id = v.profissional_id
"""


def consulta_json(row, agora: datetime) -> dict:
    return {
        "id": row["id"], "status": row["status"], "inicio": row["inicio"], "fim": row["fim"],
        "vaga_id": row["vaga_id"], "paciente_id": row["paciente_id"], "paciente": row["paciente"],
        "profissional": row["profissional"], "tipo_profissional": row["tipo_profissional"],
        "canal_origem": row["canal_origem"], "origem_lista_espera": bool(row["origem_lista_espera"]),
        "token": row["token"],
        "pendente_confirmacao": R.pendente_confirmacao(row["status"], dt(row["inicio"]), agora),
    }


def ler_consulta(con, consulta_id: int):
    row = con.execute(CONSULTA_SQL + " WHERE c.id = ?", (consulta_id,)).fetchone()
    if row is None:
        raise ErroNegocio(404, "consulta-nao-encontrada", "Consulta não encontrada",
                          f"Não existe consulta com id {consulta_id}.")
    return row


# ---------------------------------------------------------------- serviços de domínio

def criar_consulta(con, *, vaga_id, paciente_id, canal_origem, agora, ator,
                   idem_key=None, oferta_id=None):
    """RF-010 / RF-011 / RF-020 / RNF-INT-02. Devolve (consulta_id, criada?)."""
    if idem_key:
        existente = con.execute("SELECT id, paciente_id, vaga_id FROM consultas WHERE idempotency_key = ?", (idem_key,)).fetchone()
        if existente:
            if existente["paciente_id"] != paciente_id or existente["vaga_id"] != vaga_id:
                raise ErroNegocio(409, "chave-reutilizada", "Chave reutilizada", "Use uma nova chave para outra operação.")
            return existente["id"], False

    if oferta_id is None:
        expirar_ofertas(con, agora, "sistema")      # AU-10: não depender do job periódico
    vaga = obter(con, "vagas", vaga_id, "vaga")
    obter(con, "pacientes", paciente_id, "paciente")
    prof = obter(con, "profissionais", vaga["profissional_id"], "profissional")
    inicio = dt(vaga["inicio"])

    if inicio <= agora:  # RN-03
        raise ErroNegocio(422, "vaga-no-passado", "Vaga já passou", "Só é possível agendar em vagas futuras.")

    ocupada = con.execute(
        "SELECT 1 FROM consultas WHERE vaga_id = ? AND status IN ('AGENDADA','CONFIRMADA')", (vaga_id,)
    ).fetchone()
    if ocupada:  # RN-01
        raise ErroNegocio(409, "vaga-ocupada", "Vaga ocupada", "Esta vaga já tem uma consulta ativa.")

    reservada = con.execute(
        "SELECT id FROM ofertas WHERE vaga_id = ? AND status = 'PENDENTE' AND id IS NOT ?", (vaga_id, oferta_id)
    ).fetchone()
    if reservada:
        raise ErroNegocio(409, "vaga-reservada", "Vaga reservada",
                          "Esta vaga está oferecida a um paciente da lista de espera.")

    duplicada = con.execute(
        """SELECT 1 FROM consultas c JOIN vagas v ON v.id = c.vaga_id
             JOIN profissionais pr ON pr.id = v.profissional_id
            WHERE c.paciente_id = ? AND c.status IN ('AGENDADA','CONFIRMADA')
              AND pr.tipo = ? AND substr(v.inicio, 1, 10) = ?""",
        (paciente_id, prof["tipo"], vaga["inicio"][:10]),
    ).fetchone()
    if duplicada:  # RN-02
        raise ErroNegocio(409, "consulta-duplicada-no-dia", "Consulta duplicada",
                          f"O paciente já tem consulta ativa com {prof['tipo']} neste dia.")

    try:
        cur = con.execute(
            """INSERT INTO consultas (vaga_id, paciente_id, status, canal_origem, origem_lista_espera,
                                      token, idempotency_key, criada_em)
               VALUES (?,?,?,?,?,?,?,?)""",
            (vaga_id, paciente_id, R.AGENDADA, canal_origem, 1 if oferta_id else 0,
             secrets.token_urlsafe(16), idem_key, iso(agora)),
        )
    except sqlite3.IntegrityError:  # corrida entre duas requisições: o índice único protege a RN-01
        raise ErroNegocio(409, "vaga-ocupada", "Vaga ocupada", "Esta vaga acabou de ser ocupada.")

    consulta_id = cur.lastrowid
    for tipo, quando in R.horarios_lembrete(inicio, agora):  # RF-020 / RN-04
        con.execute("INSERT INTO lembretes (consulta_id, tipo, programado_para) VALUES (?,?,?)",
                    (consulta_id, tipo, iso(quando)))
    auditar(con, agora, ator, "AGENDAR", "consulta", consulta_id, f"vaga={vaga_id} paciente={paciente_id}")
    return consulta_id, True


def ofertar_vaga(con, vaga_id, agora, ator):
    """RF-031: oferece a vaga ao primeiro compatível da lista de espera (RN-05, RN-06)."""
    vaga = con.execute(
        "SELECT v.*, pr.tipo FROM vagas v JOIN profissionais pr ON pr.id = v.profissional_id WHERE v.id = ?",
        (vaga_id,),
    ).fetchone()
    if not R.oferece_para_lista_espera(dt(vaga["inicio"]), agora):
        return None
    if con.execute("SELECT 1 FROM consultas WHERE vaga_id = ? AND status IN ('AGENDADA','CONFIRMADA') "
                   "UNION ALL SELECT 1 FROM ofertas WHERE vaga_id = ? AND status = 'PENDENTE'",
                   (vaga_id, vaga_id)).fetchone():
        return None          # AU-10: nunca ofertar vaga já ocupada ou já ofertada
    candidato = con.execute(
        """SELECT le.* FROM lista_espera le
            WHERE le.status = 'AGUARDANDO' AND le.tipo_profissional = ?
              AND NOT EXISTS (SELECT 1 FROM ofertas o WHERE o.lista_espera_id = le.id AND o.vaga_id = ?)
              AND NOT EXISTS (SELECT 1 FROM consultas c JOIN vagas v ON v.id = c.vaga_id
                               JOIN profissionais pr ON pr.id = v.profissional_id
                              WHERE c.paciente_id = le.paciente_id AND c.status IN ('AGENDADA','CONFIRMADA')
                                AND pr.tipo = le.tipo_profissional AND substr(v.inicio,1,10) = ?)
            ORDER BY le.prioridade, le.entrou_em, le.id
            LIMIT 1""",
        (vaga["tipo"], vaga_id, vaga["inicio"][:10]),
    ).fetchone()
    if candidato is None:
        return None
    expira = agora + timedelta(hours=R.VALIDADE_OFERTA_H)
    cur = con.execute(
        "INSERT INTO ofertas (lista_espera_id, vaga_id, ofertada_em, expira_em) VALUES (?,?,?,?)",
        (candidato["id"], vaga_id, iso(agora), iso(expira)),
    )
    con.execute("UPDATE lista_espera SET status = 'OFERTADO' WHERE id = ?", (candidato["id"],))
    auditar(con, agora, ator, "OFERTAR", "oferta", cur.lastrowid,
            f"vaga={vaga_id} lista_espera={candidato['id']}")
    return cur.lastrowid


def cancelar_consulta(con, consulta_id, agora, ator, resultado="cancelou"):
    """RF-030: cancela, libera a vaga e dispara a oferta à lista de espera."""
    c = ler_consulta(con, consulta_id)
    if not R.pode_transicionar(c["status"], R.CANCELADA):
        raise ErroNegocio(409, "transicao-invalida", "Transição inválida",
                          f"Consulta {c['status']} não pode ser cancelada.")
    if dt(c["inicio"]) <= agora:    # AU-17: depois do horário, registre presença ou falta (RN-07/08)
        raise ErroNegocio(422, "consulta-passada", "Consulta já passou", "Registre presença ou falta.")
    con.execute("UPDATE consultas SET status = ?, cancelada_em = ? WHERE id = ?",
                (R.CANCELADA, iso(agora), consulta_id))
    con.execute("UPDATE lembretes SET status = 'CANCELADO' WHERE consulta_id = ? AND status = 'PENDENTE'",
                (consulta_id,))
    auditar(con, agora, ator, "CANCELAR", "consulta", consulta_id)
    fechar_tarefas_da_consulta(con, consulta_id, agora, ator, resultado)     # AU-15
    return ofertar_vaga(con, c["vaga_id"], agora, ator)


def confirmar_consulta(con, consulta_id, agora, ator) -> bool:
    """RF-021: confirma (idempotente). Devolve False se a consulta não pode ser confirmada."""
    c = ler_consulta(con, consulta_id)
    if c["status"] == R.CONFIRMADA:
        return True
    if not R.pode_transicionar(c["status"], R.CONFIRMADA) or dt(c["inicio"]) <= agora:
        return False
    con.execute("UPDATE consultas SET status = ?, confirmada_em = ? WHERE id = ?", (R.CONFIRMADA, iso(agora), consulta_id))
    auditar(con, agora, ator, "CONFIRMAR", "consulta", consulta_id)
    return True


def criar_tarefa(con, agora, *, consulta_id, paciente_id, tipo, motivo) -> int:
    """Abre tarefa para a recepção, sem duplicar uma igual que ainda esteja aberta."""
    # AU-03: sem consulta, só é "igual" se o motivo (que traz telefone e texto) for o mesmo;
    # antes, remetentes desconhecidos diferentes caíam na mesma tarefa.
    existente = con.execute("SELECT id FROM tarefas WHERE status = 'ABERTA' AND tipo = ? AND consulta_id IS ? "
                            "AND paciente_id IS ? AND (consulta_id IS NOT NULL OR motivo = ?)",
                            (tipo, consulta_id, paciente_id, motivo)).fetchone()
    if existente:
        return existente["id"]
    cur = con.execute("INSERT INTO tarefas (consulta_id, paciente_id, tipo, motivo, criada_em) VALUES (?,?,?,?,?)",
                      (consulta_id, paciente_id, tipo, motivo, iso(agora)))
    auditar(con, agora, "sistema", "ABRIR_TAREFA", "tarefa", cur.lastrowid, tipo)
    return cur.lastrowid


def aguardando_resposta(con, consulta_id) -> bool:
    """Há um pedido ou uma pergunta em aberto? Então um "sim" solto não identifica o que se aceita."""
    if con.execute("SELECT 1 FROM tarefas WHERE consulta_id = ? AND status = 'ABERTA' "
                   "AND tipo IN ('REMARCAR','RESPONDER')", (consulta_id,)).fetchone():
        return True
    ultima = con.execute("SELECT acao FROM mensagens WHERE consulta_id = ? AND direcao = 'ENTRADA' "
                         "ORDER BY id DESC LIMIT 1", (consulta_id,)).fetchone()
    return bool(ultima) and ultima["acao"] == "PEDIR_CANCELAMENTO"


def fechar_tarefas_da_consulta(con, consulta_id, agora, ator, resultado):
    con.execute("UPDATE tarefas SET status = 'CONCLUIDA', concluida_em = ?, concluida_por = ?, resultado = ? "
                "WHERE consulta_id = ? AND status = 'ABERTA' AND tipo <> 'URGENTE'",   # urgência só uma pessoa encerra
                (iso(agora), ator, resultado, consulta_id))


def expirar_ofertas(con, agora, ator) -> int:
    vencidas = con.execute(
        "SELECT * FROM ofertas WHERE status = 'PENDENTE' AND expira_em <= ?", (iso(agora),)
    ).fetchall()
    for o in vencidas:
        con.execute("UPDATE ofertas SET status = 'EXPIRADA' WHERE id = ?", (o["id"],))
        con.execute("UPDATE lista_espera SET status = 'AGUARDANDO' WHERE id = ?", (o["lista_espera_id"],))
        auditar(con, agora, ator, "EXPIRAR_OFERTA", "oferta", o["id"])
        ofertar_vaga(con, o["vaga_id"], agora, ator)
    return len(vencidas)


def oferta_json(con, oferta_id):
    o = con.execute(
        """SELECT o.*, p.nome AS paciente, v.inicio, pr.nome AS profissional, pr.tipo AS tipo_profissional
             FROM ofertas o JOIN lista_espera le ON le.id = o.lista_espera_id
             JOIN pacientes p ON p.id = le.paciente_id JOIN vagas v ON v.id = o.vaga_id
             JOIN profissionais pr ON pr.id = v.profissional_id WHERE o.id = ?""",
        (oferta_id,),
    ).fetchone()
    return dict(o) if o else None


API = "/api/v1"

# ---------------------------------------------------------------- rotas: autenticação

MAX_FALHAS_LOGIN, JANELA_LOGIN_MIN = 5, 15       # AU-09 / RNF-SEC-04
_SENHA_INEXISTENTE = hash_senha("conta-inexistente")
# A trava de escrita do SQLite não é uma fila justa: com muitos logins juntos, alguns esperavam além do limite.
# Dentro do processo, as gravações de login (curtas) passam uma de cada vez.
_FILA_DE_LOGIN = threading.Lock()


def _exigir_tentativas_disponiveis(con, ator: str, agora: datetime):
    falhas = con.execute("SELECT COUNT(*) FROM auditoria WHERE acao = 'LOGIN_FALHOU' AND ator = ? AND quando > ?",
                         (ator, iso(agora - timedelta(minutes=JANELA_LOGIN_MIN)))).fetchall()[0][0]
    if falhas >= MAX_FALHAS_LOGIN:
        log.warning("Login bloqueado temporariamente por excesso de tentativas")
        raise ErroNegocio(429, "muitas-tentativas", "Muitas tentativas",
                          f"Aguarde {JANELA_LOGIN_MIN} minutos para tentar de novo.",
                          {"Retry-After": str(JANELA_LOGIN_MIN * 60)})


@app.post(f"{API}/auth/login", tags=["Autenticação"], summary="Autenticar usuário")
def login(dados: LoginIn, con=BANCO_SEM_TRAVA, agora=Depends(relogio)):
    # AU-04: o hash da senha (lento de propósito) é calculado SEM trava de escrita no banco.
    falha = f"anonimo:{dados.login[:30]}"
    _exigir_tentativas_disponiveis(con, falha, agora)
    linhas = con.execute("SELECT * FROM usuarios WHERE login = ?", (dados.login,)).fetchall()
    u = linhas[0] if linhas else None
    # usuário inexistente também paga o custo do hash, para o tempo de resposta não revelar contas
    confere = confere_senha(dados.senha, u["senha_hash"], u["sal"]) if u else \
        confere_senha(dados.senha, *_SENHA_INEXISTENTE) and False
    with _FILA_DE_LOGIN:
        con.execute("BEGIN IMMEDIATE")
        _exigir_tentativas_disponiveis(con, falha, agora)       # reconfere: tentativas em paralelo
        if not confere or credencial_publica_recusada(dados.login, dados.senha):
            auditar(con, agora, falha, "LOGIN_FALHOU", "usuario", None)
            con.commit()  # a tentativa falha fica na auditoria mesmo com o erro abaixo
            raise ErroNegocio(401, "credenciais-invalidas", "Login ou senha inválidos",
                              "Confira os dados e tente de novo.")
        token, exp = emitir_token(u["login"], u["perfil"])
        auditar(con, agora, f"{u['perfil']}:{u['login']}", "LOGIN", "usuario", u["id"])
        con.commit()
    return {"token": token, "tipo": "Bearer", "expira_em": exp, "login": u["login"], "nome": u["nome"], "perfil": u["perfil"]}


@app.get(f"{API}/auth/eu", tags=["Autenticação"], summary="Quem está logado")
def eu(usuario: Usuario = Depends(usuario_atual)):
    return {"login": usuario.login, "perfil": usuario.perfil}


# ---------------------------------------------------------------- rotas: cadastros

@app.post(f"{API}/pacientes", status_code=201, tags=["Cadastros"], summary="Cadastrar paciente")
def criar_paciente(dados: PacienteIn, response: Response, con=BANCO,
                   agora=Depends(relogio), ator=Depends(ATOR_EQUIPE)):
    try:
        cur = con.execute(
            "INSERT INTO pacientes (cns, cpf, nome, telefone, canal, microarea, criado_em) VALUES (?,?,?,?,?,?,?)",
            (dados.cns, dados.cpf, dados.nome, dados.telefone, dados.canal, dados.microarea, iso(agora)),
        )
    except sqlite3.IntegrityError:
        raise ErroNegocio(409, "paciente-duplicado", "Paciente já cadastrado", "CNS ou CPF já existe.")
    auditar(con, agora, ator, "CADASTRAR", "paciente", cur.lastrowid)
    response.headers["Location"] = f"{API}/pacientes/{cur.lastrowid}"
    return dict(obter(con, "pacientes", cur.lastrowid, "paciente"))


@app.get(f"{API}/pacientes", tags=["Cadastros"], summary="Buscar pacientes por nome, CNS ou CPF")
def listar_pacientes(busca: str = "", limit: int = Query(50, ge=1, le=200), con=BANCO,
                     agora=Depends(relogio), _u=Depends(SO_EQUIPE)):
    auditar_leitura(con, agora, _u.ator)
    termo = f"%{busca}%"
    rows = con.execute(
        "SELECT * FROM pacientes WHERE nome LIKE ? OR cns LIKE ? OR cpf LIKE ? ORDER BY nome LIMIT ?",
        (termo, termo, termo, limit),
    ).fetchall()
    return [dict(r) for r in rows]


@app.get(f"{API}/pacientes/{{paciente_id}}", tags=["Cadastros"], summary="Ler paciente")
def ler_paciente(paciente_id: int, con=BANCO, agora=Depends(relogio), _u=Depends(SO_EQUIPE)):
    paciente = dict(obter(con, "pacientes", paciente_id, "paciente"))
    auditar_leitura(con, agora, _u.ator, paciente_id)
    return paciente


@app.post(f"{API}/profissionais", status_code=201, tags=["Cadastros"], summary="Cadastrar profissional")
def criar_profissional(dados: ProfissionalIn, con=BANCO, agora=Depends(relogio), ator=Depends(ATOR_GERENTE)):
    cur = con.execute("INSERT INTO profissionais (nome, tipo) VALUES (?,?)", (dados.nome, dados.tipo))
    auditar(con, agora, ator, "CADASTRAR", "profissional", cur.lastrowid)
    return dict(obter(con, "profissionais", cur.lastrowid, "profissional"))


@app.get(f"{API}/profissionais", tags=["Cadastros"], summary="Listar profissionais")
def listar_profissionais(con=BANCO, _u=Depends(SO_EQUIPE)):
    return [dict(r) for r in con.execute("SELECT * FROM profissionais ORDER BY nome")]


# ---------------------------------------------------------------- rotas: agenda e vagas

@app.post(f"{API}/agendas", status_code=201, tags=["Agenda"], summary="Abrir agenda e gerar vagas")
def abrir_agenda(dados: AgendaIn, con=BANCO, agora=Depends(relogio), ator=Depends(ATOR_GERENTE)):
    obter(con, "profissionais", dados.profissional_id, "profissional")
    try:
        vagas = R.gerar_vagas(dados.data, dados.inicio, dados.fim, dados.duracao_min)
    except ValueError:
        raise ErroNegocio(422, "dados-invalidos", "Dados inválidos", "Data ou horário inexistente.")
    if not vagas:
        raise ErroNegocio(422, "agenda-vazia", "Agenda vazia", "O período não comporta nenhuma vaga.")
    criadas = 0
    for ini, fim in vagas:
        cur = con.execute("INSERT OR IGNORE INTO vagas (profissional_id, inicio, fim) VALUES (?,?,?)",
                          (dados.profissional_id, iso(ini), iso(fim)))
        criadas += cur.rowcount
    auditar(con, agora, ator, "ABRIR_AGENDA", "profissional", dados.profissional_id,
            f"{dados.data} {dados.inicio}-{dados.fim} ({criadas} vagas)")
    return {"profissional_id": dados.profissional_id, "data": dados.data,
            "vagas_criadas": criadas, "vagas_ja_existentes": len(vagas) - criadas}


@app.get(f"{API}/vagas", tags=["Agenda"], summary="Listar vagas")
def listar_vagas(data: str = Query(..., pattern=r"^\d{4}-\d{2}-\d{2}$"),
                 tipo: str | None = Query(None, pattern="^(medico|enfermeiro|dentista)$"),
                 livres: bool = True, con=BANCO, agora=Depends(relogio), _u=Depends(SO_EQUIPE)):
    expirar_ofertas(con, agora, "sistema")          # AU-10
    rows = con.execute(
        """SELECT v.*, pr.nome AS profissional, pr.tipo,
                  EXISTS (SELECT 1 FROM consultas c WHERE c.vaga_id = v.id
                           AND c.status IN ('AGENDADA','CONFIRMADA')) AS ocupada,
                  EXISTS (SELECT 1 FROM ofertas o WHERE o.vaga_id = v.id AND o.status = 'PENDENTE') AS reservada
             FROM vagas v JOIN profissionais pr ON pr.id = v.profissional_id
            WHERE substr(v.inicio,1,10) = ? AND (? IS NULL OR pr.tipo = ?)
            ORDER BY v.inicio, pr.nome""",
        (data, tipo, tipo),
    ).fetchall()
    saida = []
    for r in rows:
        livre = not r["ocupada"] and not r["reservada"] and dt(r["inicio"]) > agora
        if livres and not livre:
            continue
        saida.append({"id": r["id"], "inicio": r["inicio"], "fim": r["fim"], "profissional_id": r["profissional_id"],
                      "profissional": r["profissional"], "tipo": r["tipo"], "livre": livre,
                      "reservada_lista_espera": bool(r["reservada"])})
    return saida


# ---------------------------------------------------------------- rotas: consultas

@app.post(f"{API}/consultas", status_code=201, tags=["Consultas"], summary="Agendar consulta")
def agendar(dados: ConsultaIn, response: Response, con=BANCO, agora=Depends(relogio),
            ator=Depends(ATOR_EQUIPE),
            idempotency_key: str | None = Header(None, description="Repetir com a mesma chave não duplica")):
    consulta_id, criada = criar_consulta(con, vaga_id=dados.vaga_id, paciente_id=dados.paciente_id,
                                         canal_origem=dados.canal_origem, agora=agora, ator=ator,
                                         idem_key=idempotency_key)
    if not criada:
        response.status_code = 200
    response.headers["Location"] = f"{API}/consultas/{consulta_id}"
    return consulta_json(ler_consulta(con, consulta_id), agora)


@app.get(f"{API}/consultas", tags=["Consultas"], summary="Consultar agenda do dia")
def listar_consultas(data: str = Query(..., pattern=r"^\d{4}-\d{2}-\d{2}$"), status: str | None = None,
                     pendentes: bool = False, con=BANCO, agora=Depends(relogio), _u=Depends(SO_EQUIPE)):
    rows = con.execute(CONSULTA_SQL + " WHERE substr(v.inicio,1,10) = ? AND (? IS NULL OR c.status = ?)"
                       " ORDER BY v.inicio", (data, status, status)).fetchall()
    itens = [consulta_json(r, agora) for r in rows]
    return [i for i in itens if i["pendente_confirmacao"]] if pendentes else itens


@app.get(f"{API}/consultas/{{consulta_id}}", tags=["Consultas"], summary="Ler consulta")
def ler(consulta_id: int, con=BANCO, agora=Depends(relogio), _u=Depends(SO_EQUIPE)):
    return consulta_json(ler_consulta(con, consulta_id), agora)


@app.post(f"{API}/consultas/{{consulta_id}}/cancelamento", tags=["Consultas"],
          summary="Cancelar consulta e liberar vaga")
def cancelar(consulta_id: int, con=BANCO, agora=Depends(relogio), ator=Depends(ATOR_EQUIPE)):
    oferta_id = cancelar_consulta(con, consulta_id, agora, ator)
    return {"consulta": consulta_json(ler_consulta(con, consulta_id), agora),
            "oferta_lista_espera": oferta_json(con, oferta_id) if oferta_id else None}


@app.post(f"{API}/consultas/{{consulta_id}}/presenca", tags=["Consultas"],
          summary="Registrar presença ou falta")
def registrar_presenca(consulta_id: int, dados: PresencaIn, con=BANCO,
                       agora=Depends(relogio), ator=Depends(ATOR_EQUIPE)):
    c = ler_consulta(con, consulta_id)
    novo = R.COMPARECEU if dados.compareceu else R.FALTOU
    if not R.pode_transicionar(c["status"], novo):
        raise ErroNegocio(409, "transicao-invalida", "Transição inválida",
                          f"Consulta {c['status']} não pode virar {novo}.")
    if not R.pode_registrar(dados.compareceu, dt(c["inicio"]), agora):  # RN-07
        raise ErroNegocio(422, "fora-do-horario", "Fora do horário",
                          "Presença só a partir de 30 min antes; falta só depois do horário da consulta.")
    con.execute("UPDATE consultas SET status = ? WHERE id = ?", (novo, consulta_id))
    auditar(con, agora, ator, novo, "consulta", consulta_id)
    fechar_tarefas_da_consulta(con, consulta_id, agora, ator, novo.lower())    # AU-15
    return consulta_json(ler_consulta(con, consulta_id), agora)


@app.post(f"{API}/confirmacoes/{{token}}", tags=["Paciente"],
          summary="Confirmar ou cancelar consulta pelo link")
def responder_lembrete(token: str, dados: RespostaLembreteIn, con=BANCO, agora=Depends(relogio)):
    row = con.execute("SELECT id, status FROM consultas WHERE token = ?", (token,)).fetchone()
    if row is None:
        raise ErroNegocio(404, "link-invalido", "Link inválido", "Este link de confirmação não existe.")
    c = ler_consulta(con, row["id"])
    if dt(c["inicio"]) <= agora:
        raise ErroNegocio(422, "consulta-passada", "Consulta já passou", "Não é mais possível responder.")
    oferta = None
    if dados.acao == "confirmar":
        if not confirmar_consulta(con, c["id"], agora, "paciente:link"):  # idempotente
            raise ErroNegocio(409, "transicao-invalida", "Transição inválida",
                              f"Consulta {c['status']} não pode ser confirmada.")
        fechar_tarefas_da_consulta(con, c["id"], agora, "paciente:link", "confirmou")
    else:
        oferta = cancelar_consulta(con, c["id"], agora, "paciente:link")
        fechar_tarefas_da_consulta(con, c["id"], agora, "paciente:link", "cancelou")
    atual = ler_consulta(con, c["id"])
    return {"id": atual["id"], "status": atual["status"], "inicio": atual["inicio"],
            "paciente": R.primeiro_nome(atual["paciente"]), "vaga_oferecida_a_lista_espera": oferta is not None}


@app.get(f"{API}/confirmacoes/{{token}}", tags=["Paciente"], summary="Dados mínimos da consulta para a tela do link")
def ver_link(token: str, con=BANCO, agora=Depends(relogio)):
    row = con.execute("SELECT id FROM consultas WHERE token = ?", (token,)).fetchone()
    if row is None:
        raise ErroNegocio(404, "link-invalido", "Link inválido", "Este link de confirmação não existe.")
    c = ler_consulta(con, row["id"])
    return {"paciente": R.primeiro_nome(c["paciente"]), "inicio": c["inicio"], "status": c["status"],
            "unidade": R.NOME_UNIDADE}


# ---------------------------------------------------------------- rotas: lista de espera

@app.post(f"{API}/lista-espera", status_code=201, tags=["Lista de espera"], summary="Entrar na lista de espera")
def entrar_lista(dados: ListaEsperaIn, con=BANCO, agora=Depends(relogio), ator=Depends(ATOR_EQUIPE)):
    obter(con, "pacientes", dados.paciente_id, "paciente")
    ja = con.execute(
        "SELECT 1 FROM lista_espera WHERE paciente_id = ? AND tipo_profissional = ? "
        "AND status IN ('AGUARDANDO','OFERTADO')", (dados.paciente_id, dados.tipo_profissional),
    ).fetchone()
    if ja:
        raise ErroNegocio(409, "ja-na-lista", "Já está na lista",
                          "O paciente já aguarda vaga para este tipo de profissional.")
    cur = con.execute(
        "INSERT INTO lista_espera (paciente_id, tipo_profissional, prioridade, entrou_em) VALUES (?,?,?,?)",
        (dados.paciente_id, dados.tipo_profissional, dados.prioridade, iso(agora)),
    )
    auditar(con, agora, ator, "ENTRAR_LISTA", "lista_espera", cur.lastrowid)
    return dict(obter(con, "lista_espera", cur.lastrowid, "registro"))


@app.get(f"{API}/lista-espera", tags=["Lista de espera"], summary="Ver a lista, na ordem de atendimento (RN-06)")
def ver_lista(tipo: str | None = None, con=BANCO, agora=Depends(relogio), _u=Depends(SO_EQUIPE)):
    expirar_ofertas(con, agora, "sistema")          # AU-10
    rows = con.execute(
        """SELECT le.*, p.nome AS paciente,
                  (SELECT o.id FROM ofertas o WHERE o.lista_espera_id = le.id AND o.status = 'PENDENTE') AS oferta_id
             FROM lista_espera le JOIN pacientes p ON p.id = le.paciente_id
            WHERE le.status IN ('AGUARDANDO','OFERTADO') AND (? IS NULL OR le.tipo_profissional = ?)
            ORDER BY le.tipo_profissional, le.prioridade, le.entrou_em, le.id""",
        (tipo, tipo),
    ).fetchall()
    return [dict(r) for r in rows]


@app.get(f"{API}/ofertas/{{oferta_id}}", tags=["Lista de espera"], summary="Ler oferta")
def ler_oferta(oferta_id: int, con=BANCO, _u=Depends(SO_EQUIPE)):
    o = oferta_json(con, oferta_id)
    if o is None:
        raise ErroNegocio(404, "oferta-nao-encontrada", "Oferta não encontrada", f"Oferta {oferta_id} não existe.")
    return o


def _oferta_pendente(con, oferta_id, agora):
    o = obter(con, "ofertas", oferta_id, "oferta")
    if o["status"] != "PENDENTE" or dt(o["expira_em"]) <= agora:
        raise ErroNegocio(409, "oferta-indisponivel", "Oferta indisponível",
                          "A oferta já foi respondida ou expirou.")
    return o


@app.post(f"{API}/ofertas/{{oferta_id}}/aceite", status_code=201, tags=["Lista de espera"],
          summary="Aceitar vaga oferecida")
def aceitar_oferta(oferta_id: int, con=BANCO, agora=Depends(relogio), ator=Depends(ATOR_EQUIPE)):
    o = _oferta_pendente(con, oferta_id, agora)
    le = obter(con, "lista_espera", o["lista_espera_id"], "registro")
    consulta_id, _ = criar_consulta(con, vaga_id=o["vaga_id"], paciente_id=le["paciente_id"],
                                    canal_origem="remoto", agora=agora, ator=ator, oferta_id=oferta_id)
    con.execute("UPDATE ofertas SET status = 'ACEITA' WHERE id = ?", (oferta_id,))
    con.execute("UPDATE lista_espera SET status = 'ATENDIDO' WHERE id = ?", (le["id"],))
    auditar(con, agora, ator, "ACEITAR_OFERTA", "oferta", oferta_id, f"consulta={consulta_id}")
    return consulta_json(ler_consulta(con, consulta_id), agora)


@app.post(f"{API}/ofertas/{{oferta_id}}/recusa", tags=["Lista de espera"],
          summary="Recusar vaga oferecida e notificar próximo da fila")
def recusar_oferta(oferta_id: int, con=BANCO, agora=Depends(relogio), ator=Depends(ATOR_EQUIPE)):
    o = _oferta_pendente(con, oferta_id, agora)
    con.execute("UPDATE ofertas SET status = 'RECUSADA' WHERE id = ?", (oferta_id,))
    con.execute("UPDATE lista_espera SET status = 'AGUARDANDO' WHERE id = ?", (o["lista_espera_id"],))
    auditar(con, agora, ator, "RECUSAR_OFERTA", "oferta", oferta_id)
    proxima = ofertar_vaga(con, o["vaga_id"], agora, ator)
    return {"recusada": oferta_id, "proxima_oferta": oferta_json(con, proxima) if proxima else None}


# ---------------------------------------------------------------- rotas: lembretes (worker)

@app.post(f"{API}/jobs/lembretes", tags=["Lembretes"],
          summary="Processar lembretes vencidos e ofertas expiradas")
def processar_lembretes(con=BANCO, agora=Depends(relogio), ator=Depends(ATOR_JOB)):
    """Registra lembretes vencidos no ambiente de teste; não envia mensagens."""
    expiradas = expirar_ofertas(con, agora, ator)
    base = os.environ.get("AGENDAUBS_URL", "http://localhost:8000")
    vencidos = con.execute(
        """SELECT l.id AS lembrete_id, l.tipo AS tipo_lembrete, c.id, c.status, c.token,
                  v.inicio, p.nome AS paciente, p.telefone, p.canal
             FROM lembretes l
             JOIN consultas c ON c.id = l.consulta_id
             JOIN vagas v ON v.id = c.vaga_id
             JOIN pacientes p ON p.id = c.paciente_id
            WHERE l.status = 'PENDENTE' AND l.programado_para <= ?
            ORDER BY l.programado_para""",
        (iso(agora),),
    ).fetchall()
    enviados = []
    for r in vencidos:
        if r["status"] not in R.ATIVOS or dt(r["inicio"]) <= agora:
            con.execute("UPDATE lembretes SET status = 'CANCELADO' WHERE id = ?", (r["lembrete_id"],))
            continue
        msg = R.montar_mensagem(r["paciente"], dt(r["inicio"]), f"{base}/#confirmar/{r['token']}")
        con.execute("UPDATE lembretes SET status = 'ENVIADO', mensagem = ?, enviado_em = ? WHERE id = ?",
                    (msg, iso(agora), r["lembrete_id"]))
        enviados.append({"lembrete_id": r["lembrete_id"], "consulta_id": r["id"], "tipo": r["tipo_lembrete"],
                         "canal": r["canal"], "telefone": mascarar_telefone(r["telefone"]),
                         "telefone_completo": r["telefone"], "mensagem": msg})
    # Sem resposta até 12h antes, cria tarefa de contato para a recepção.
    tarefas_criadas = 0
    limite = iso(agora + timedelta(hours=R.JANELA_PENDENTE_CONFIRMACAO_H))
    for c in con.execute(
        """SELECT c.id, c.paciente_id, v.inicio FROM consultas c JOIN vagas v ON v.id = c.vaga_id
            WHERE c.status = 'AGENDADA' AND v.inicio > ? AND v.inicio <= ?
              AND NOT EXISTS (SELECT 1 FROM tarefas t WHERE t.consulta_id = c.id AND t.tipo = 'LIGAR')""",
        (iso(agora), limite)).fetchall():
        criar_tarefa(con, agora, consulta_id=c["id"], paciente_id=c["paciente_id"], tipo="LIGAR",
                     motivo=f"Sem resposta aos lembretes. Consulta em {dt(c['inicio']):%d/%m às %H:%M}.")
        tarefas_criadas += 1
    if enviados or expiradas or tarefas_criadas:
        auditar(con, agora, ator, "PROCESSAR_LEMBRETES", "job", None,
                f"enviados={len(enviados)} ofertas_expiradas={expiradas} tarefas={tarefas_criadas}")
    return {"executado_em": iso(agora), "enviados": enviados, "ofertas_expiradas": expiradas,
            "tarefas_criadas": tarefas_criadas}


@app.get(f"{API}/lembretes", tags=["Lembretes"], summary="Lembretes de uma consulta")
def listar_lembretes(consulta_id: int, con=BANCO, _u=Depends(SO_EQUIPE)):
    return [dict(r) for r in con.execute(
        "SELECT * FROM lembretes WHERE consulta_id = ? ORDER BY programado_para", (consulta_id,))]


# ---------------------------------------------------------------- rotas: IA (mensagens) e tarefas da recepção

@app.post(f"{API}/mensagens/recebidas", tags=["IA e tarefas"],
          summary="Interpretar resposta do paciente ou abrir tarefa para a recepção")
def mensagem_recebida(dados: MensagemRecebidaIn, con=BANCO, agora=Depends(relogio), ator=Depends(ATOR_CANAL),
                      idempotency_key: str | None = Header(None, max_length=200,
                                                           description="Identificador da mensagem no provedor")):
    """Recebe respostas no ambiente de teste; não há conexão com provedor de mensagens."""
    if not idempotency_key:
        return processar_mensagem(con, dados, agora, ator)
    conteudo = hashlib.sha256(dados.model_dump_json().encode()).hexdigest()
    anterior = con.execute("SELECT conteudo, resposta FROM idempotencia_mensagens WHERE chave = ?",
                           (idempotency_key,)).fetchone()
    if anterior:
        if anterior["conteudo"] != conteudo:
            raise ErroNegocio(409, "chave-reutilizada", "Chave reutilizada", "Use uma nova chave para outra mensagem.")
        return json.loads(anterior["resposta"])
    resultado = processar_mensagem(con, dados, agora, ator)
    con.execute("INSERT INTO idempotencia_mensagens VALUES (?,?,?,?)",
                (idempotency_key, conteudo, json.dumps(resultado, ensure_ascii=False), iso(agora)))
    return resultado


def processar_mensagem(con, dados: MensagemRecebidaIn, agora: datetime, ator: str) -> dict:
    alvos = con.execute(
        """SELECT c.id, c.paciente_id, c.status, v.inicio, p.nome FROM consultas c
             JOIN vagas v ON v.id = c.vaga_id JOIN pacientes p ON p.id = c.paciente_id
            WHERE p.telefone = ? AND c.status IN ('AGENDADA','CONFIRMADA') AND v.inicio > ?
              AND (? IS NULL OR c.id = ?)
            ORDER BY v.inicio""", (dados.telefone, iso(agora), dados.consulta_id, dados.consulta_id)).fetchall()
    alvo = alvos[0] if len(alvos) == 1 else None
    if dados.consulta_id is None and con.execute("SELECT COUNT(*) FROM pacientes WHERE telefone=?", (dados.telefone,)).fetchone()[0] > 1:
        alvo = None
    leitura = ia.interpretar(dados.texto)
    tarefa_id, oferta = None, None
    motivo_guarda, esclarecer = "consulta-nao-identificada", False
    risco = emergencia.detectar(dados.texto)
    if risco:   # AU-11: prevalece sobre qualquer ação administrativa; nada na consulta muda
        pacientes_tel = con.execute("SELECT id,nome FROM pacientes WHERE telefone=?", (dados.telefone,)).fetchall()
        consulta_id = alvo["id"] if alvo else None
        paciente_id = alvo["paciente_id"] if alvo else (pacientes_tel[0]["id"] if len(pacientes_tel) == 1 else None)
        acao, motivo_guarda = "URGENTE", f"emergencia-{risco}"
        tarefa_id = criar_tarefa(con, agora, consulta_id=consulta_id, paciente_id=paciente_id, tipo="URGENTE",
                                 motivo=f"Possível {emergencia.NOME_RISCO[risco]} (mensagem de {dados.telefone}). "
                                        "Ligar agora.")
    elif alvo is None:
        pacientes_tel = con.execute("SELECT id,nome FROM pacientes WHERE telefone=?", (dados.telefone,)).fetchall()
        pac = pacientes_tel[0] if len(pacientes_tel) == 1 else None
        acao, consulta_id, paciente_id = ("AMBIGUA" if alvos else "SEM_CONSULTA"), None, pac["id"] if pac else None
        tarefa_id = criar_tarefa(con, agora, consulta_id=None, paciente_id=paciente_id, tipo="RESPONDER",
                                 motivo=f"Mensagem de {dados.telefone} sem consulta futura: \"{dados.texto[:200]}\"")
        nome, inicio = (pac["nome"] if pac else ""), None
    else:
        consulta_id, paciente_id, nome, inicio = alvo["id"], alvo["paciente_id"], alvo["nome"], dt(alvo["inicio"])
        # AU-02: o modelo sugere; só a guarda determinística autoriza alterar a consulta.
        decisao = guarda.decidir(dados.texto, leitura, ia.interpretar, aguardando_resposta(con, consulta_id))
        motivo_guarda, esclarecer = decisao.motivo, decisao.esclarecer
        if decisao.acao == guarda.CONFIRMAR and confirmar_consulta(con, consulta_id, agora, "ia:" + ia.VERSAO):
            acao = "CONFIRMOU"
            fechar_tarefas_da_consulta(con, consulta_id, agora, "ia:" + ia.VERSAO, "confirmou")
        elif decisao.acao == guarda.PEDIR_CANCELAMENTO:
            acao = "PEDIR_CANCELAMENTO"
        elif decisao.acao == guarda.REMARCAR:
            acao = "TAREFA_REMARCAR"
            tarefa_id = criar_tarefa(con, agora, consulta_id=consulta_id, paciente_id=paciente_id, tipo="REMARCAR",
                                     motivo=f"Pediu para remarcar: \"{dados.texto[:200]}\"")
        else:  # dúvida, contradição, pergunta ou baixa confiança: a consulta não muda (ADR-07)
            acao = "TAREFA_RESPONDER"
            provavel = leitura["intencao_provavel"]
            tarefa_id = criar_tarefa(con, agora, consulta_id=consulta_id, paciente_id=paciente_id, tipo="RESPONDER",
                                     motivo=f"IA não teve certeza (talvez \"{provavel}\", {leitura['confianca']:.0%}): "
                                            f"\"{dados.texto[:200]}\"")
    if acao == "URGENTE":
        resposta = emergencia.orientacao(risco)
    elif acao == "PEDIR_CANCELAMENTO":
        token = ler_consulta(con, consulta_id)["token"]
        base = os.getenv("AGENDAUBS_URL", "http://localhost:8000")
        resposta = f"Para confirmar o cancelamento, abra {base}/#confirmar/{token}. Sua consulta continua marcada até você confirmar."
    elif acao == "AMBIGUA":
        resposta = "Não foi possível identificar a consulta com segurança. A recepção vai ajudar."
    else:
        resposta = R.resposta_automatica("ESCLARECER" if esclarecer else acao, nome, inicio)
    # O modelo queria confirmar ou cancelar e a ação não aconteceu como sugerida.
    bloqueio = (leitura["intencao"], acao) not in (("confirmar", "CONFIRMOU"), ("cancelar", "PEDIR_CANCELAMENTO")) \
        and leitura["intencao"] in ("confirmar", "cancelar")
    con.execute("INSERT INTO mensagens (paciente_id, consulta_id, direcao, texto, intencao, confianca, acao, criada_em) "
                "VALUES (?,?,?,?,?,?,?,?)", (paciente_id, consulta_id, "ENTRADA", dados.texto, leitura["intencao_provavel"],
                                            leitura["confianca"], acao, iso(agora)))
    con.execute("INSERT INTO mensagens (paciente_id, consulta_id, direcao, texto, acao, criada_em) VALUES (?,?,?,?,?,?)",
                (paciente_id, consulta_id, "SAIDA", resposta, acao, iso(agora)))
    auditar(con, agora, ator, "MENSAGEM_RECEBIDA", "consulta", consulta_id,
            f"modelo={ia.VERSAO} intencao={leitura['intencao_provavel']} conf={leitura['confianca']} acao={acao} "
            f"guarda={guarda.VERSAO} motivo={motivo_guarda} bloqueio={'sim' if bloqueio else 'nao'} "
            f"encaminhado={'sim' if tarefa_id else 'nao'}")
    return {"consulta_id": consulta_id, "interpretacao": leitura, "acao": acao, "resposta_automatica": resposta,
            "tarefa_id": tarefa_id, "vaga_oferecida_a_lista_espera": oferta is not None}


@app.get(f"{API}/tarefas", tags=["IA e tarefas"], summary="Consultar tarefas da recepção")
def listar_tarefas(status: str = Query("ABERTA", pattern="^(ABERTA|CONCLUIDA)$"), con=BANCO,
                   agora=Depends(relogio), _u=Depends(SO_EQUIPE)):
    rows = con.execute(
        """SELECT t.*, p.nome AS paciente, p.telefone, v.inicio, c.status AS status_consulta,
                  (SELECT m.texto FROM mensagens m WHERE m.paciente_id = t.paciente_id AND m.direcao = 'ENTRADA'
                    ORDER BY m.id DESC LIMIT 1) AS ultima_mensagem
             FROM tarefas t LEFT JOIN pacientes p ON p.id = t.paciente_id
             LEFT JOIN consultas c ON c.id = t.consulta_id LEFT JOIN vagas v ON v.id = c.vaga_id
            WHERE t.status = ?
            ORDER BY CASE t.tipo WHEN 'URGENTE' THEN -1 WHEN 'LIGAR' THEN 0 WHEN 'REMARCAR' THEN 1 ELSE 2 END,
                     COALESCE(v.inicio, t.criada_em), t.id""", (status,)).fetchall()
    return [dict(r) for r in rows]


@app.post(f"{API}/tarefas/{{tarefa_id}}/conclusao", tags=["IA e tarefas"],
          summary="Registrar resultado do contato")
def concluir_tarefa(tarefa_id: int, dados: ConclusaoTarefaIn, con=BANCO, agora=Depends(relogio),
                    ator=Depends(ATOR_EQUIPE)):
    t = obter(con, "tarefas", tarefa_id, "tarefa")
    if t["status"] != "ABERTA":
        raise ErroNegocio(409, "tarefa-concluida", "Tarefa já concluída", "Esta tarefa já foi resolvida.")
    oferta = None
    if t["consulta_id"] and dados.resultado == "confirmou":
        if not confirmar_consulta(con, t["consulta_id"], agora, ator):
            raise ErroNegocio(409, "transicao-invalida", "Transição inválida", "A consulta não pode mais ser confirmada.")
    elif t["consulta_id"] and dados.resultado == "cancelou":
        c = ler_consulta(con, t["consulta_id"])
        if c["status"] in R.ATIVOS:
            oferta = cancelar_consulta(con, t["consulta_id"], agora, ator)
    elif dados.resultado == "remarcou":
        if not t["consulta_id"] or not dados.vaga_id:
            raise ErroNegocio(422, "vaga-obrigatoria", "Escolha a nova vaga", "Informe o horário para concluir a remarcação.")
        from .portal import remarcar_consulta
        nova, oferta = remarcar_consulta(con, t["consulta_id"], dados.vaga_id, agora, ator)
    con.execute("UPDATE tarefas SET status = 'CONCLUIDA', concluida_em = ?, concluida_por = ?, resultado = ? WHERE id = ?",
                (iso(agora), ator, dados.resultado, tarefa_id))
    auditar(con, agora, ator, "CONCLUIR_TAREFA", "tarefa", tarefa_id, dados.resultado)
    return {"tarefa": dict(obter(con, "tarefas", tarefa_id, "tarefa")),
            "oferta_lista_espera": oferta_json(con, oferta) if oferta else None}


# ---------------------------------------------------------------- rotas: gestão

def _periodo(inicio: str, fim: str):
    try:
        date.fromisoformat(inicio), date.fromisoformat(fim)
    except ValueError:      # AU-21: "2027-02-30" tem o formato certo e não existe
        raise ErroNegocio(422, "dados-invalidos", "Dados inválidos", "Data inexistente.")
    return inicio, fim + "T23:59:59"


@app.get(f"{API}/indicadores", tags=["Gestão"], summary="Consultar indicadores")
def indicadores(inicio: str = Query(..., pattern=r"^\d{4}-\d{2}-\d{2}$"),
                fim: str = Query(..., pattern=r"^\d{4}-\d{2}-\d{2}$"), con=BANCO, _u=Depends(SO_GERENTE)):
    a, b = _periodo(inicio, fim)
    rows = con.execute(CONSULTA_SQL + " WHERE v.inicio BETWEEN ? AND ?", (a, b)).fetchall()
    pres = sum(r["status"] == R.COMPARECEU for r in rows)
    falt = sum(r["status"] == R.FALTOU for r in rows)
    nao_cancel = [r for r in rows if r["status"] != R.CANCELADA]
    confirmadas = sum(r["confirmada_em"] is not None for r in nao_cancel)
    canc_24h = sum(
        r["status"] == R.CANCELADA and r["cancelada_em"]
        and R.oferece_para_lista_espera(dt(r["inicio"]), dt(r["cancelada_em"]))
        for r in rows
    )
    reaproveitadas = sum(bool(r["origem_lista_espera"]) and r["status"] != R.CANCELADA for r in rows)
    reaproveitadas_compareceram = sum(bool(r["origem_lista_espera"]) and r["status"] == R.COMPARECEU for r in rows)
    remotas = sum(r["canal_origem"] == "remoto" for r in rows)
    por_prof = {}
    for r in rows:
        d = por_prof.setdefault(r["profissional"], {"profissional": r["profissional"], "tipo": r["tipo_profissional"],
                                                    "presencas": 0, "faltas": 0})
        d["presencas"] += r["status"] == R.COMPARECEU
        d["faltas"] += r["status"] == R.FALTOU
    for d in por_prof.values():
        d["absenteismo_pct"] = R.absenteismo(d["presencas"], d["faltas"])
    return {
        "periodo": {"inicio": inicio, "fim": fim},
        "consultas": len(rows), "presencas": pres, "faltas": falt,
        "absenteismo_pct": R.absenteismo(pres, falt),
        "confirmacao_pct": R.taxa(confirmadas, len(nao_cancel)),
        "canceladas_com_24h": canc_24h, "vagas_reaproveitadas": reaproveitadas,
        "reaproveitamento_pct": R.taxa(reaproveitadas, canc_24h),
        "vagas_reaproveitadas_com_presenca": reaproveitadas_compareceram,
        "agendamento_remoto_pct": R.taxa(remotas, len(rows)),
        **_indicadores_ofertas(con, a, b),
        **_indicadores_ia(con, a, b),
        "por_profissional": sorted(por_prof.values(), key=lambda d: d["profissional"]),
    }


def _indicadores_ofertas(con, a, b) -> dict:
    """Ofertas à lista de espera para vagas do período. Aceita não é o mesmo que aproveitada com presença."""
    total, aceitas = con.execute(
        "SELECT COUNT(*), COALESCE(SUM(o.status = 'ACEITA'), 0) FROM ofertas o JOIN vagas v ON v.id = o.vaga_id "
        "WHERE v.inicio BETWEEN ? AND ?", (a, b)).fetchone()
    return {"ofertas_feitas": total, "ofertas_aceitas": aceitas}


def _indicadores_ia(con, a, b) -> dict:
    """RF-094: quanto a IA resolveu sozinha e quanto foi para a recepção."""
    ent = con.execute("SELECT acao FROM mensagens WHERE direcao = 'ENTRADA' AND criada_em BETWEEN ? AND ?", (a, b)).fetchall()
    auto = sum(m["acao"] in ("CONFIRMOU", "CANCELOU") for m in ent)
    abertas = con.execute("SELECT COUNT(*) FROM tarefas WHERE status = 'ABERTA'").fetchone()[0]
    return {"mensagens_recebidas": len(ent), "resolvidas_pela_ia_pct": R.taxa(auto, len(ent)), "tarefas_abertas": abertas}


@app.get(f"{API}/faltosos", tags=["Gestão"], summary="Consultar faltas por região ou bairro")
def faltosos(inicio: str = Query(..., pattern=r"^\d{4}-\d{2}-\d{2}$"),
             fim: str = Query(..., pattern=r"^\d{4}-\d{2}-\d{2}$"), con=BANCO, _u=Depends(GERENTE_OU_ACS)):
    a, b = _periodo(inicio, fim)
    # AU-13: o ACS vê apenas as microáreas vinculadas ao próprio login; sem vínculo, nada.
    rows = con.execute(CONSULTA_SQL + " WHERE c.status = 'FALTOU' AND v.inicio BETWEEN ? AND ? "
                       "AND (? <> 'acs' OR p.microarea IN (SELECT microarea FROM acs_microareas WHERE login = ?)) "
                       "ORDER BY v.inicio", (a, b, _u.perfil, _u.login)).fetchall()
    grupos: dict[str, list] = {}
    for r in rows:
        grupos.setdefault(r["microarea"] or "sem microárea", []).append(
            {"paciente": r["paciente"], "telefone": mascarar_telefone(r["telefone"]), "data": r["inicio"],
             "profissional": r["tipo_profissional"]})
    return [{"microarea": k, "faltosos": v} for k, v in sorted(grupos.items())]


@app.get(f"{API}/auditoria", tags=["Gestão"], summary="Consultar trilha de auditoria")
def ver_auditoria(entidade: str | None = None, entidade_id: int | None = None,
                  limit: int = Query(100, ge=1, le=500), con=BANCO, _u=Depends(SO_GERENTE)):
    rows = con.execute(
        "SELECT * FROM auditoria WHERE (? IS NULL OR entidade = ?) AND (? IS NULL OR entidade_id = ?) "
        "ORDER BY id DESC LIMIT ?", (entidade, entidade, entidade_id, entidade_id, limit),
    ).fetchall()
    return [dict(r) for r in rows]


# ---------------------------------------------------------------- base de teste e front-end

@app.post(f"{API}/demo/seed", tags=["Base de teste"], summary="Carregar dados fictícios de teste")
def demo_seed(con=BANCO, agora=Depends(relogio), ator=Depends(ATOR_GERENTE)):   # AU-08
    if not modo_demo():
        raise ErroNegocio(403, "base-teste-desligada", "Base de teste desativada",
                          "Disponível apenas com AGENDAUBS_DEMO=1.")
    from .seed import popular
    if con.execute("SELECT COUNT(*) FROM profissionais").fetchone()[0]:
        raise ErroNegocio(409, "ja-populado", "Banco já populado",
                          "Apague o arquivo do banco de teste para carregá-lo novamente.")
    return popular(con, agora)


from .fhir import router as fhir_router  # noqa: E402  (precisa de BANCO e relogio definidos acima)

from .portal import router as portal_router
app.include_router(portal_router)
app.include_router(fhir_router)
app.mount("/static", StaticFiles(directory=STATIC), name="static")


_ERROS = {"401": "Não autenticado", "403": "Sem permissão", "404": "Não encontrado", "409": "Conflito com o estado atual",
          "422": "Dados inválidos", "503": "Banco temporariamente indisponível"}


def _contrato() -> dict:
    """AU-18: acrescenta ao OpenAPI gerado o esquema de segurança e os erros em problem+json."""
    if app.openapi_schema:
        return app.openapi_schema
    doc = FastAPI.openapi(app)
    componentes = doc.setdefault("components", {})
    componentes["securitySchemes"] = {"bearerAuth": {"type": "http", "scheme": "bearer"}}
    componentes["schemas"]["Problema"] = {"type": "object", "properties": {
        c: {"type": "integer" if c == "status" else "string"} for c in ("type", "title", "status", "detail", "instance")}}
    corpo = {"application/problem+json": {"schema": {"$ref": "#/components/schemas/Problema"}}}
    for caminho, operacoes in doc["paths"].items():
        for metodo, op in operacoes.items():
            codigos = {"422", "503"}
            if any(p["name"] == "authorization" for p in op.get("parameters", [])):
                op["security"] = [{"bearerAuth": []}]
                codigos |= {"401", "403"}
            if "{" in caminho:
                codigos.add("404")
            if metodo != "get":
                codigos.add("409")
            for codigo in sorted(codigos):
                op["responses"][codigo] = {"description": _ERROS[codigo], "content": corpo}
    return doc


app.openapi = _contrato


@app.get("/", include_in_schema=False)
def front():
    return FileResponse(STATIC / "index.html")
