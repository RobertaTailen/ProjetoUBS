"""Verifica ausência de métricas de inteligência quando nenhum modelo responde."""
import os
import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from app.ia.config import ConfigIA
from app.ia.excecoes import FalhaProvedor
from app.ia.providers.base import Disponibilidade
from ml import avaliar_ai_core


class SemResposta:
    nome = "lmstudio"
    modelo = "contrato-de-teste-sem-modelo-real"

    def disponibilidade(self):
        return Disponibilidade(True, "contrato-de-teste")

    def gerar(self, *args):
        raise FalhaProvedor("erro-http")


os.environ["AGENDAUBS_DEMO"] = "1"
with patch.object(avaliar_ai_core, "criar_provedor", return_value=SemResposta()), \
     patch.object(avaliar_ai_core, "carregar_config", return_value=ConfigIA()):
    resultado = avaliar_ai_core.avaliar(True)
    assert resultado["modelo_real"] is None
    assert resultado["respostas_llm_recebidas"] == 0
    assert resultado["comparacao"]["llm_isolado"]["acuracia"] is None
print("Contrato de teste sem geração: coluna LLM permanece pendente, sem métrica de inteligência simulada.")
