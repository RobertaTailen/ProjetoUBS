"""Identidade do backend permanece efêmera e fora da telemetria."""
import math
from dataclasses import dataclass, field
from datetime import datetime
from uuid import uuid4

from ..parametros import FUSO
from ..tools.permissions import Contexto, FalhaFerramenta


@dataclass(frozen=True)
class ContextoExecucao:
    identidade: str = field(repr=False)
    perfil: str
    agora: datetime
    prazo: float
    interacao: str = field(default_factory=lambda: uuid4().hex)

    def __post_init__(self):
        if not isinstance(self.identidade, str) or not self.identidade.strip() or len(self.identidade) > 128 or self.perfil not in ("paciente", "profissional", "gerente"):
            raise FalhaFerramenta("sem-permissao")
        if not isinstance(self.agora, datetime) or not math.isfinite(self.prazo):
            raise FalhaFerramenta("parametros-invalidos")
        object.__setattr__(self, "agora", self.agora.replace(tzinfo=FUSO) if self.agora.tzinfo is None else self.agora.astimezone(FUSO))

    def ferramentas(self):
        return Contexto(self.perfil, self.agora)


@dataclass
class Execucao:
    """Estado da interação, criado a cada chamada; nunca guardado no painel/log."""
    contexto: ContextoExecucao
    estado: str = "recebida"
    resultados: list = field(default_factory=list)
    agente: str | None = None
    dominio: str | None = None
    intencao: str | None = None
    ferramentas_autorizadas: tuple[str, ...] = ()
    parametros_validados: dict = field(default_factory=dict)
