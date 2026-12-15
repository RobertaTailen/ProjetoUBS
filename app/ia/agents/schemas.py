"""Contratos internos estritos; identidade não é entrada de agente ou ferramenta."""
from typing import Literal

from pydantic import Field

from ..tools.schemas import Estrito

NomeAgente = Literal["agendamento", "conhecimento", "gestao"]


class Pedido(Estrito):
    texto: str = Field(min_length=1, max_length=500)
    ferramenta: str = Field(pattern=r"^[a-z_]{1,64}$")
    estrategia: Literal["regras", "ml", "recuperacao", "llm"] = "regras"


class Resultado(Estrito):
    agente: NomeAgente
    ferramenta: str
    parametros: dict
    dados: dict
    codigo: Literal["sucesso", "sem-fonte"] = "sucesso"
