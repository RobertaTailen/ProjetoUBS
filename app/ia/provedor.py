"""Seleção de adaptadores. O domínio não conhece o transporte do fornecedor."""
from .config import ConfigIA
from .contratos import InterpretacaoLLM
from .prompting import TEXTOS
from .providers.base import ProvedorLLM
from .providers.lmstudio import LMStudio
from .providers.simulado import Simulado


def criar_provedor(config: ConfigIA) -> ProvedorLLM:
    if config.provedor == "simulado":
        saida = InterpretacaoLLM(intent="outro", requires_clarification=True, requested_date=None,
                                 preferred_period=None, requires_human=False, suggested_action="esclarecer",
                                 response=TEXTOS["esclarecer"], source_ids=[])
        return Simulado(saida.model_dump_json())
    return LMStudio(config)
