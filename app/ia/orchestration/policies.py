"""Decomposição finita e especializações de domínio, sem duplicar o router."""
import re

from .. import routing
from ..agents.management import INDISPONIVEL
from ..classificador import normalizar
from ..parametros import Esclarecer

DIVISOR = re.compile(r"[?;\n]+\s*|\s+e\s+(?=(?:quais|qual|como|estou|existe|tem)\b)", re.IGNORECASE)


def partes(texto):
    resultado = tuple(p.strip(" .") for p in DIVISOR.split(texto) if p.strip(" ."))
    if not 1 <= len(resultado) <= 2 or len({normalizar(p) for p in resultado}) != len(resultado):
        raise Esclarecer("Envie até dois pedidos diferentes, de áreas distintas, por vez.")
    return resultado


def decidir(texto, contexto):
    consulta = re.sub(r"\bcomo confirmar\b", "como posso confirmar", texto, flags=re.IGNORECASE)
    d = routing.decidir(consulta, contexto)
    if d.codigo not in ("emergencia", "bloqueio", "convencional") and d.nome != "buscar_conhecimento":
        if INDISPONIVEL.search(normalizar(texto)):
            return routing.Decisao("regras", "consultar_indicadores", "consulta")
    return d
