"""Identidade, auditoria e resumo sem SDK; ferramentas reutilizam a ponte anterior."""
import importlib.metadata
import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path

from .. import auth
from ..comum import auditar, relogio
from ..ia.tools.permissions import FalhaFerramenta
from ..isolamento import caminho_isolado

RELATORIO = Path(__file__).resolve().parents[2]/"ml"/"relatorio_mcp.json"
CODIGOS = frozenset(("sucesso","token-invalido","sem-permissao","escrita-bloqueada",
    "ferramenta-inexistente","limite-chamadas","chamada-repetida","parametros-invalidos",
    "parametros-inseguros","resultado-invalido","resultado-excessivo","resultado-inseguro",
    "backend-indisponivel","timeout","limite-concorrencia","erro-interno"))


def conexao(*, leitura=False, timeout=1):
    banco = caminho_isolado(existente=True)
    con = sqlite3.connect(banco.as_uri()+("?mode=ro" if leitura else "?mode=rw"), uri=True, timeout=timeout)
    con.row_factory = sqlite3.Row
    if leitura:
        con.execute("PRAGMA query_only=ON")
    return con


def identidade(token):
    try:
        d = auth.ler_token(token) if isinstance(token,str) and len(token) <= 4096 else None
        if not d or not isinstance(d.get("sub"),str) or not 1 <= len(d["sub"]) <= 64:
            raise ValueError()
        if d["perfil"] not in ("paciente","profissional","gerente"):
            raise ValueError()
        with closing(conexao(leitura=True)) as con:
            u = con.execute("SELECT perfil FROM usuarios WHERE login=?", (d["sub"],)).fetchone()
        if not u or u["perfil"] != d["perfil"]:
            raise ValueError()
        return auth.Usuario(d["sub"],u["perfil"])
    except Exception as exc:
        raise FalhaFerramenta("token-invalido") from exc


def registrar(usuario, evento):
    # Apenas campos técnicos fixos; entradas/resultados nunca entram nesta função.
    dados = {k:evento[k] for k in ("etapa","nome","resultado","duracao_ms","protocolo") if k in evento}
    dados["resultado"] = dados.get("resultado") if dados.get("resultado") in CODIGOS else "erro-interno"
    with closing(conexao()) as con, con:
        auditar(con,relogio(),usuario.ator,"MCP_LOCAL","mcp",None,json.dumps(dados,ensure_ascii=False))


def painel():
    try:
        sdk = importlib.metadata.version("mcp")
    except importlib.metadata.PackageNotFoundError:
        sdk = None
    avaliacao = None
    try:
        if RELATORIO.stat().st_size > 32000:
            raise ValueError()
        from ..schemas_mcp import ResumoAvaliacao
        avaliacao = ResumoAvaliacao.model_validate_json(RELATORIO.read_bytes()).model_dump()
    except (OSError,ValueError):
        pass
    return {"automatico":False,"transporte":"stdio","sdk":sdk,"estado":"inicializacao-separada",
            "metricas_compartilhadas":False,"avaliacao":avaliacao,
            "nota":"Relatório sintético separado. O aplicativo não observa processos MCP ativos."}
