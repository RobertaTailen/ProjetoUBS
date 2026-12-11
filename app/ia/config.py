"""Configuração local e imutável por operação; nenhum valor vem do pedido HTTP."""
import os
import re
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ConfigIA(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", allow_inf_nan=False)
    habilitada: bool = False
    provedor: str = "lmstudio"
    base_url: str = "http://127.0.0.1:1234/v1"
    modelo: str = ""
    timeout_s: float = Field(5, ge=0.1, le=30)
    temperatura: float = Field(0.1, ge=0, le=1)
    max_tokens: int = Field(512, ge=64, le=2048)
    modo: str = "sombra"

    @field_validator("base_url")
    @classmethod
    def somente_local(cls, valor):
        u = urlsplit(valor)
        if (u.scheme != "http" or u.hostname not in ("localhost", "127.0.0.1", "::1")
                or u.username or u.password or u.query or u.fragment or u.path.rstrip("/") != "/v1"):
            raise ValueError("O provedor deve usar HTTP em loopback e caminho /v1")
        porta = u.port if u.port is not None else 80
        if not 1 <= porta <= 65535:
            raise ValueError("Porta inválida")
        host = "[::1]" if u.hostname == "::1" else "127.0.0.1"
        return f"http://{host}:{porta}/v1"

    @field_validator("provedor")
    @classmethod
    def provedor_conhecido(cls, valor):
        if valor not in ("lmstudio", "simulado"):
            raise ValueError("Provedor não suportado")
        return valor

    @field_validator("modelo")
    @classmethod
    def nome_seguro(cls, valor):
        if valor and not re.fullmatch(r"[a-zA-Z0-9._/@:+-]{1,160}", valor):
            raise ValueError("Identificador de modelo inválido")
        return valor

    @field_validator("modo")
    @classmethod
    def modo_conhecido(cls, valor):
        if valor not in ("sombra", "assistido"):
            raise ValueError("Use sombra ou assistido")
        return valor


def carregar_config() -> ConfigIA:
    return ConfigIA(
        habilitada=os.getenv("AGENDAUBS_AI_ENABLED", os.getenv("AGENDAUBS_LLM", "0")),
        provedor=os.getenv("AGENDAUBS_AI_PROVIDER", "lmstudio"),
        base_url=os.getenv("AGENDAUBS_AI_BASE_URL", "http://127.0.0.1:1234/v1"),
        modelo=os.getenv("AGENDAUBS_AI_MODEL", os.getenv("AGENDAUBS_LLM_MODEL", "")),
        timeout_s=os.getenv("AGENDAUBS_AI_TIMEOUT_SECONDS", "5"),
        temperatura=os.getenv("AGENDAUBS_AI_TEMPERATURE", "0.1"),
        max_tokens=os.getenv("AGENDAUBS_AI_MAX_TOKENS", "512"),
        modo=os.getenv("AGENDAUBS_AI_MODE", "sombra"),
    )
