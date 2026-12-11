"""Leituras gerenciais da IA; autorização pertence às rotas."""
import json
from pathlib import Path

from ..ia import service
from ..ia.telemetria import metricas

RELATORIO = Path(__file__).resolve().parents[2] / "ml" / "relatorio_ai_core.json"


def status():
    return service.status()


def resumo():
    return metricas.resumo()


def avaliacoes():
    try:
        relatorio = json.loads(RELATORIO.read_text(encoding="utf-8"))
        if not isinstance(relatorio, dict):
            raise ValueError("Relatório inválido")
    except (OSError, ValueError):
        return {"disponivel": False, "motivo": "avaliacao-ainda-nao-disponivel"}
    return {"disponivel": True, "relatorio": relatorio}
