"""A política recebe contexto interno; o plano do modelo nunca declara permissões."""
from dataclasses import dataclass
from datetime import datetime

from .registry import ESCRITAS_BLOQUEADAS, REGISTRO


@dataclass(frozen=True)
class Contexto:
    perfil: str
    agora: datetime


class FalhaFerramenta(Exception):
    def __init__(self, codigo: str):
        self.codigo = codigo
        super().__init__(codigo)


def autorizar(nome: str, perfil: str):
    if nome in ESCRITAS_BLOQUEADAS:
        raise FalhaFerramenta("escrita-bloqueada")
    f = REGISTRO.get(nome)
    if f is None:
        raise FalhaFerramenta("ferramenta-inexistente")
    if perfil not in f.perfis:
        raise FalhaFerramenta("sem-permissao")
    return f
