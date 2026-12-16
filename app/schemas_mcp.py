"""Relatório gerencial estrito; somente medições sintéticas sem parâmetros ou resultados."""
from pydantic import BaseModel, ConfigDict, Field


class ResumoAvaliacao(BaseModel):
    model_config = ConfigDict(extra="forbid",strict=True,allow_inf_nan=False)
    origem: str = Field(pattern="^avaliacao-local-sintetica$")
    data: str = Field(max_length=40)
    sdk: str = Field(max_length=20)
    protocolo: str = Field(pattern=r"^20\d\d-\d\d-\d\d$")
    conexoes: int = Field(ge=0)
    encerramentos: int = Field(ge=0)
    chamadas: int = Field(ge=0)
    autorizadas: int = Field(ge=0)
    bloqueadas: int = Field(ge=0)
    falhas: int = Field(ge=0)
    erros_validacao: int = Field(ge=0)
    equivalencias: int = Field(ge=0)
    ferramentas: list[str] = Field(max_length=7)
    media_ms: float | None = Field(ge=0)
    p95_ms: float | None = Field(ge=0)
    integracao_conforme: bool
    geracoes: int = Field(0,ge=0,le=0)
