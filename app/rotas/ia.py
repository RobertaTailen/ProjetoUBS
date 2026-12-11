"""Painel de IA, somente leitura e exclusivo do gerente."""
from fastapi import APIRouter, Depends

from ..comum import API
from ..schemas_ia import AvaliacoesIA, MetricasIA, PainelFerramentas, StatusIA
from ..servicos import ferramentas_ia, gestao_ia
from .dependencias import SO_GERENTE

router = APIRouter(prefix=API + "/ia", tags=["Inteligência Artificial"], dependencies=[Depends(SO_GERENTE)])


@router.get("/status", response_model=StatusIA)
def status():
    return gestao_ia.status()


@router.get("/metricas", response_model=MetricasIA)
def metricas():
    return gestao_ia.resumo()


@router.get("/avaliacoes", response_model=AvaliacoesIA, response_model_exclude_unset=True)
def avaliacoes():
    return gestao_ia.avaliacoes()


@router.get("/ferramentas", response_model=PainelFerramentas)
def ferramentas():
    return ferramentas_ia.painel()
