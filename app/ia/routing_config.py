"""Alternativa determinística de desenvolvimento, desligada por padrão."""
import os

from pydantic import BaseModel, ConfigDict, Field


class ConfigRouter(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, allow_inf_nan=False)
    habilitado: bool = False
    timeout_s: float = Field(5, ge=.1, le=5)


def carregar():
    return ConfigRouter(habilitado=os.getenv("AGENDAUBS_AI_ROUTER_ENABLED", "0"),
                        timeout_s=os.getenv("AGENDAUBS_AI_ROUTER_TIMEOUT_SECONDS", "5"))
