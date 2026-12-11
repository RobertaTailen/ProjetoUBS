from fastapi import APIRouter, Depends

from ..comum import API, BANCO, relogio
from ..schemas import ListaEsperaIn
from ..servicos import lista_espera
from .dependencias import ATOR_EQUIPE, SO_EQUIPE

router = APIRouter(prefix=API, tags=["Lista de espera"])


@router.post("/lista-espera", status_code=201, summary="Entrar na lista de espera")
def entrar_lista(dados: ListaEsperaIn, con=BANCO, agora=Depends(relogio), ator=Depends(ATOR_EQUIPE)):
    return lista_espera.entrar_na_lista(con, dados, agora, ator)


@router.get("/lista-espera", summary="Ver a lista, na ordem de atendimento (RN-06)")
def ver_lista(tipo: str | None = None, con=BANCO, agora=Depends(relogio), _u=Depends(SO_EQUIPE)):
    return lista_espera.ver_lista(con, tipo, agora)


@router.get("/ofertas/{oferta_id}", summary="Ler oferta")
def ler_oferta(oferta_id: int, con=BANCO, _u=Depends(SO_EQUIPE)):
    return lista_espera.ler_oferta(con, oferta_id)


@router.post("/ofertas/{oferta_id}/aceite", status_code=201, summary="Aceitar vaga oferecida")
def aceitar_oferta(oferta_id: int, con=BANCO, agora=Depends(relogio), ator=Depends(ATOR_EQUIPE)):
    return lista_espera.aceitar_oferta(con, oferta_id, agora, ator)


@router.post("/ofertas/{oferta_id}/recusa", summary="Recusar vaga oferecida e notificar próximo da fila")
def recusar_oferta(oferta_id: int, con=BANCO, agora=Depends(relogio), ator=Depends(ATOR_EQUIPE)):
    return lista_espera.recusar_oferta(con, oferta_id, agora, ator)
