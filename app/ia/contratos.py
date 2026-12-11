"""Saída do modelo é dado não confiável. Nenhum campo autoriza uma operação."""
import json
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

Intencao = Literal["confirmar", "cancelar", "remarcar", "agendar", "informacao", "humano", "outro"]
AcaoSugerida = Literal["consultas", "agendar", "espera", "esclarecer", "recepcao", "informar"]


class InterpretacaoLLM(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    intent: Intencao
    requires_clarification: bool
    requested_date: str | None
    preferred_period: Literal["manha", "tarde"] | None
    requires_human: bool
    suggested_action: AcaoSugerida
    response: str = Field(min_length=1, max_length=1000)
    source_ids: list[str] = Field(max_length=5)

    @field_validator("requested_date")
    @classmethod
    def data_valida(cls, valor):
        if valor is not None and (len(valor) != 10 or date.fromisoformat(valor).isoformat() != valor):
            raise ValueError("Data inválida")
        return valor

    @model_validator(mode="after")
    def coerencia(self):
        acoes = {"confirmar": {"consultas", "esclarecer", "recepcao"},
                 "cancelar": {"consultas", "esclarecer", "recepcao"},
                 "remarcar": {"consultas", "esclarecer", "recepcao"},
                 "agendar": {"agendar", "esclarecer", "recepcao"},
                 "informacao": {"informar", "espera", "recepcao", "esclarecer"},
                 "humano": {"recepcao"}, "outro": {"recepcao", "esclarecer"}}
        if self.suggested_action not in acoes[self.intent]:
            raise ValueError("Intenção e ação contraditórias")
        if self.requires_human != (self.suggested_action == "recepcao"):
            raise ValueError("Encaminhamento contraditório")
        if self.requires_clarification != (self.suggested_action == "esclarecer"):
            raise ValueError("Esclarecimento contraditório")
        if self.intent not in ("agendar", "remarcar") and (self.requested_date or self.preferred_period):
            raise ValueError("Preferência fora de domínio")
        if self.intent != "informacao" and self.source_ids:
            raise ValueError("Fontes fora do domínio")
        return self


def _sem_duplicatas(pares):
    saida = {}
    for chave, valor in pares:
        if chave in saida:
            raise ValueError("Campo JSON repetido")
        saida[chave] = valor
    return saida


def validar_saida(texto: str) -> InterpretacaoLLM:
    if len(texto) > 8000:
        raise ValueError("Saída excessiva")
    return InterpretacaoLLM.model_validate(json.loads(texto, object_pairs_hook=_sem_duplicatas))
