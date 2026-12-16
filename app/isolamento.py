"""Proteção opt-in para ensaios sintéticos; sem dependência de serviços ou SDK."""
import json
import os
import tempfile
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path

_ENSAIO = ContextVar("elosaude_banco_isolado_obrigatorio",default=False)


@contextmanager
def exigir_banco_isolado():
    """A guarda sobrevive à perda de variáveis de ambiente dentro da fixture."""
    token = _ENSAIO.set(True)
    try:
        yield
    finally:
        _ENSAIO.reset(token)


def caminho_isolado(caminho=None, *, existente=False):
    raiz_texto = os.environ.get("AGENDAUBS_ISOLATED_ROOT")
    banco_texto = caminho or os.environ.get("AGENDAUBS_DB")
    if not raiz_texto or not banco_texto:
        raise ValueError("banco-isolado-obrigatorio")
    raiz, banco = Path(raiz_texto), Path(banco_texto)
    temporario = Path(tempfile.gettempdir()).resolve()
    projeto = Path(__file__).resolve().parent.parent
    if (not raiz.is_absolute() or not banco.is_absolute() or raiz.absolute() != raiz.resolve()
            or banco.absolute() != banco.resolve() or not raiz.is_dir()
            or not raiz.name.startswith("elosaude-mcp-") or not raiz.resolve().is_relative_to(temporario)
            or raiz.resolve().is_relative_to(projeto) or banco.parent != raiz
            or banco.name != "synthetic.sqlite3"):
        raise ValueError("banco-isolado-invalido")
    marcador = raiz/".elosaude-synthetic.json"
    if marcador.is_symlink() or marcador.stat().st_size > 1000:
        raise ValueError("base-sintetica-nao-identificada")
    if json.loads(marcador.read_text(encoding="utf-8")) != {"versao":1,"dados":"sinteticos","banco":"synthetic.sqlite3"}:
        raise ValueError("base-sintetica-nao-identificada")
    if banco.exists() and (not banco.is_file() or banco.stat().st_nlink != 1):
        raise ValueError("banco-isolado-invalido")
    if existente and not banco.is_file():
        raise ValueError("banco-isolado-indisponivel")
    return banco


def protecao_ativa():
    return _ENSAIO.get() or "AGENDAUBS_ISOLATED_ROOT" in os.environ or os.environ.get("AGENDAUBS_MCP_ENABLED") == "1"
