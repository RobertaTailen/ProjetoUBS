"""EloSaúde — API REST (FastAPI). Monta a aplicação; as regras ficam em app.servicos.

Rode com:  uvicorn app.main:app --reload
Docs:      http://localhost:8000/docs  (OpenAPI gerado automaticamente)
"""
import asyncio
import logging
import os
import re
import sqlite3
import uuid
from contextlib import asynccontextmanager, closing
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import db
from .auth import _segredo, modo_demo
from .comum import ErroNegocio, log, relogio  # noqa: F401  (relogio: os testes substituem por aqui)
from .rotas import agendamento, autenticacao, cadastro, comunicacao, fhir, gestao, lista_espera, portal
from .seed import popular
from .servicos.comunicacao import processar_lembretes
from .servicos.gestao import banco_sem_dados

STATIC = Path(__file__).parent / "static"
INTERVALO_DO_WORKER_S = 300


def _carregar_base_de_teste_se_vazia():
    with closing(db.conectar()) as con, con:
        con.execute("BEGIN IMMEDIATE")
        if banco_sem_dados(con):
            popular(con, relogio())
            log.info("Base local de testes carregada automaticamente")


def _executar_lembretes():
    with closing(db.conectar()) as con, con:
        con.execute("BEGIN IMMEDIATE")
        processar_lembretes(con, relogio(), "worker")


async def _worker():
    while True:
        await asyncio.sleep(INTERVALO_DO_WORKER_S)
        try:
            await asyncio.to_thread(_executar_lembretes)
        except Exception:
            log.exception("Falha no processamento simulado")


@asynccontextmanager
async def ciclo_de_vida(app: FastAPI):
    _segredo()
    if not log.handlers:    # AU-22: sem isto os registros INFO da aplicação não apareciam
        saida = logging.StreamHandler()
        saida.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
        log.addHandler(saida)
        log.setLevel(logging.INFO)
    db.inicializar()
    if os.getenv("AGENDAUBS_AUTO_SEED", "1") != "0" and modo_demo():
        _carregar_base_de_teste_se_vazia()
    tarefa = asyncio.create_task(_worker()) if os.getenv("AGENDAUBS_WORKER", "0") == "1" else None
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


def problema(status: int, tipo: str, titulo: str, detalhe, instancia: str) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        media_type="application/problem+json",
        content={"type": f"/problemas/{tipo}", "title": titulo, "status": status,
                 "detail": detalhe, "instance": instancia},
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


for modulo in (autenticacao, cadastro, agendamento, lista_espera, comunicacao, gestao, portal, fhir):
    app.include_router(modulo.router)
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
