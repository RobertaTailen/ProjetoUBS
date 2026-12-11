"""Erro de negócio. Sem dependências, para poder ser usado em qualquer camada."""


class ErroNegocio(Exception):
    """Vira uma resposta application/problem+json (RFC 9457) — RNF-INT-01."""

    def __init__(self, status: int, tipo: str, titulo: str, detalhe: str, cabecalhos: dict | None = None):
        self.status, self.tipo, self.titulo, self.detalhe = status, tipo, titulo, detalhe
        self.cabecalhos = cabecalhos or {}
