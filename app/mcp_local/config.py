"""Somente stdio, ativação explícita e banco sintético temporário obrigatório."""
import math
import os
from dataclasses import dataclass

from ..isolamento import caminho_isolado


@dataclass(frozen=True)
class Config:
    timeout_s: float = 5
    max_chamadas: int = 5
    duracao_s: float = 60


def carregar():
    if os.environ.get("AGENDAUBS_MCP_ENABLED", "0") != "1" or os.environ.get("AGENDAUBS_DEMO") != "1":
        raise ValueError("mcp-desabilitado")
    if os.environ.get("AGENDAUBS_MCP_TRANSPORT", "stdio") != "stdio":
        raise ValueError("transporte-proibido")
    c = Config(float(os.environ.get("AGENDAUBS_MCP_TIMEOUT_SECONDS","5")),
               int(os.environ.get("AGENDAUBS_MCP_MAX_TOOL_CALLS","5")),
               float(os.environ.get("AGENDAUBS_MCP_SESSION_SECONDS","60")))
    if (not math.isfinite(c.timeout_s) or not .1 <= c.timeout_s <= 5
            or not 1 <= c.max_chamadas <= 5 or not math.isfinite(c.duracao_s)
            or not 10 <= c.duracao_s <= 120):
        raise ValueError("limites-invalidos")
    caminho_isolado(existente=True)
    if (len(os.environ.get("AGENDAUBS_SECRET","")) < 32
            or not os.environ.get("AGENDAUBS_MCP_TOKEN")):
        raise ValueError("credencial-obrigatoria")
    return c
