"""Contratos públicos do assistente e do painel gerencial; não expõem a saída bruta."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ConsultaResumo(BaseModel):
    inicio: str
    status: str
    profissional: str
    tipo_profissional: str


class CartaoAssistente(BaseModel):
    model_config = ConfigDict(extra="forbid")
    titulo: str = Field(max_length=100)
    texto: str = Field(max_length=300)


class RespostaAssistente(BaseModel):
    model_config = ConfigDict(extra="forbid")
    resposta: str
    acao: Literal["consultas", "agendar", "espera"] | None
    fontes: list[str]
    modo: Literal["dados_pessoais", "seguranca", "emergencia", "recuperacao", "orientacao", "classificador", "fallback"]
    consulta: ConsultaResumo | None = None
    quantidade: int | None = None
    cartoes: list[CartaoAssistente] = Field(default_factory=list, max_length=20)


class MetricasFerramentas(BaseModel):
    desde: str
    escopo: str
    interacoes: int
    chamadas: int
    aprovadas: int
    bloqueadas: int
    erros_parametros: int
    falhas: int
    acessos_negados: int
    fallbacks: int
    simuladas: int
    reais: int
    mais_utilizadas: dict[str, int]
    tempo_medio_ms: float | None
    latencia_p95_ms: float | None
    amostra_p95: int


class PainelFerramentas(BaseModel):
    habilitadas: bool
    motivo: str
    modo: str
    modelo: str
    protocolo: str
    mecanismo: str
    gate_b: str
    gate_c: str
    prompt: str
    registro: list[dict]
    escritas_bloqueadas: list[str]
    metricas: MetricasFerramentas
    avaliacao: dict | None
    roteamento: dict | None = None
    agentes: dict | None = None
    mcp: dict | None = None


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
