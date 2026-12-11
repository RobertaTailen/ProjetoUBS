from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class Disponibilidade:
    disponivel: bool
    motivo: str
    modelos: tuple[str, ...] = ()
    simulado: bool = False


@dataclass(frozen=True)
class Geracao:
    conteudo: str
    modelo: str
    tokens_entrada: int | None = None
    tokens_saida: int | None = None
    simulado: bool = False


class ProvedorLLM(Protocol):
    nome: str
    modelo: str

    def disponibilidade(self) -> Disponibilidade: ...

    def gerar(self, mensagens: list[dict], esquema: dict) -> Geracao: ...
