"""Gate restrito: a ausência de validação real não pode ser contornada por configuração."""
import os
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ConfigFerramentas(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, allow_inf_nan=False)
    habilitadas: bool = False
    timeout_s: float = Field(5, ge=0.1, le=10)
    protocolo: Literal["nativo", "estruturado"] = "nativo"


def carregar():
    return ConfigFerramentas(habilitadas=os.getenv("AGENDAUBS_AI_TOOLS_ENABLED", "0"),
                             timeout_s=os.getenv("AGENDAUBS_AI_TOOLS_TIMEOUT_SECONDS", "5"),
                             protocolo=os.getenv("AGENDAUBS_AI_TOOLS_PROTOCOL", "nativo"))


def motivo_bloqueio(config, ia, demo: bool) -> str | None:
    if not config.habilitadas:
        return "desligadas"
    if not demo:
        return "somente-dados-sinteticos"
    if not ia.habilitada:
        return "ia-desligada"
    if ia.provedor != "simulado":
        return "gate-b-c-pendentes"
    return None
