from fastapi import APIRouter, Depends, Query

from ..comum import API, BANCO, relogio
from ..servicos import gestao
from .dependencias import ATOR_GERENTE, GERENTE_OU_ACS, SO_GERENTE

router = APIRouter(prefix=API)


@router.get("/indicadores", tags=["Gestão"], summary="Consultar indicadores")
def indicadores(inicio: str = Query(..., pattern=r"^\d{4}-\d{2}-\d{2}$"),
                fim: str = Query(..., pattern=r"^\d{4}-\d{2}-\d{2}$"), con=BANCO, _u=Depends(SO_GERENTE)):
    return gestao.indicadores(con, inicio, fim)


@router.get("/faltosos", tags=["Gestão"], summary="Consultar faltas por região ou bairro")
def faltosos(inicio: str = Query(..., pattern=r"^\d{4}-\d{2}-\d{2}$"),
             fim: str = Query(..., pattern=r"^\d{4}-\d{2}-\d{2}$"), con=BANCO, _u=Depends(GERENTE_OU_ACS)):
    return gestao.faltosos(con, inicio, fim, _u.perfil, _u.login)


@router.get("/auditoria", tags=["Gestão"], summary="Consultar trilha de auditoria")
def ver_auditoria(entidade: str | None = None, entidade_id: int | None = None,
                  limit: int = Query(100, ge=1, le=500), con=BANCO, _u=Depends(SO_GERENTE)):
    return gestao.trilha(con, entidade, entidade_id, limit)


@router.post("/demo/seed", tags=["Base de teste"], summary="Carregar dados fictícios de teste")
def demo_seed(con=BANCO, agora=Depends(relogio), ator=Depends(ATOR_GERENTE)):   # AU-08
    return gestao.carregar_base_de_teste(con, agora)
