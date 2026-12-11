"""Contratos públicos do assistente e do painel gerencial; não expõem a saída bruta."""
from typing import Literal

from pydantic import BaseModel, ConfigDict


class ConsultaResumo(BaseModel):
    inicio: str
    status: str
    profissional: str
    tipo_profissional: str


class RespostaAssistente(BaseModel):
    model_config = ConfigDict(extra="forbid")
    resposta: str
    acao: Literal["consultas", "agendar", "espera"] | None
    fontes: list[str]
    modo: Literal["dados_pessoais", "seguranca", "emergencia", "recuperacao", "orientacao", "classificador", "fallback"]
    consulta: ConsultaResumo | None = None
    quantidade: int | None = None


class StatusIA(BaseModel):
    habilitada: bool
    provedor: str
    modelo: str
    modo: str
    disponivel: bool
    motivo: str
    simulado: bool
    prompts: dict[str, str]


class MetricasIA(BaseModel):
    desde: str
    escopo: str
    solicitacoes: int
    falhas: int
    fallbacks: int
    bloqueios: int
    encaminhamentos: int
    simuladas: int
    timeouts: int
    tokens_entrada: int
    tokens_saida: int
    tempo_medio_ms: float | None
    latencia_p95_ms: float | None
    amostra_p95: int


class AvaliacoesIA(BaseModel):
    disponivel: bool
    motivo: str | None = None
    relatorio: dict | None = None
