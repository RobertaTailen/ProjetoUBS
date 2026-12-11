"""Roteiro explícito para testar infraestrutura; não mede inteligência de um LLM."""
from .base import Disponibilidade, Geracao


class Simulado:
    nome = "simulado"
    modelo = "roteiro-de-teste"

    def __init__(self, conteudo: str, falha: Exception | None = None):
        self.conteudo, self.falha = conteudo, falha
        self.chamadas = 0

    def disponibilidade(self):
        return Disponibilidade(True, "simulado", (self.modelo,), True)

    def gerar(self, mensagens, esquema):
        self.chamadas += 1
        if self.falha:
            raise self.falha
        return Geracao(self.conteudo, self.modelo, simulado=True)
