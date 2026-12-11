from fastapi import APIRouter, Depends, Header, Query, Response

from ..comum import API, BANCO, relogio
from ..schemas import AgendaIn, ConsultaIn, PresencaIn, RespostaLembreteIn
from ..servicos import agendamento, ofertas
from .dependencias import ATOR_EQUIPE, ATOR_GERENTE, SO_EQUIPE

router = APIRouter(prefix=API)


@router.post("/agendas", status_code=201, tags=["Agenda"], summary="Abrir agenda e gerar vagas")
def abrir_agenda(dados: AgendaIn, con=BANCO, agora=Depends(relogio), ator=Depends(ATOR_GERENTE)):
    return agendamento.abrir_agenda(con, dados, agora, ator)


@router.get("/vagas", tags=["Agenda"], summary="Listar vagas")
def listar_vagas(data: str = Query(..., pattern=r"^\d{4}-\d{2}-\d{2}$"),
                 tipo: str | None = Query(None, pattern="^(medico|enfermeiro|dentista)$"),
                 livres: bool = True, con=BANCO, agora=Depends(relogio), _u=Depends(SO_EQUIPE)):
    return agendamento.listar_vagas(con, data, tipo, livres, agora)


@router.post("/consultas", status_code=201, tags=["Consultas"], summary="Agendar consulta")
def agendar(dados: ConsultaIn, response: Response, con=BANCO, agora=Depends(relogio),
            ator=Depends(ATOR_EQUIPE),
            idempotency_key: str | None = Header(None, description="Repetir com a mesma chave não duplica")):
    consulta_id, criada = agendamento.criar_consulta(con, vaga_id=dados.vaga_id, paciente_id=dados.paciente_id,
                                                     canal_origem=dados.canal_origem, agora=agora, ator=ator,
                                                     idem_key=idempotency_key)
    if not criada:
        response.status_code = 200
    response.headers["Location"] = f"{API}/consultas/{consulta_id}"
    return agendamento.consulta_json(agendamento.ler_consulta(con, consulta_id), agora)


@router.get("/consultas", tags=["Consultas"], summary="Consultar agenda do dia")
def listar_consultas(data: str = Query(..., pattern=r"^\d{4}-\d{2}-\d{2}$"), status: str | None = None,
                     pendentes: bool = False, con=BANCO, agora=Depends(relogio), _u=Depends(SO_EQUIPE)):
    return agendamento.consultas_do_dia(con, data, status, pendentes, agora)


@router.get("/consultas/{consulta_id}", tags=["Consultas"], summary="Ler consulta")
def ler(consulta_id: int, con=BANCO, agora=Depends(relogio), _u=Depends(SO_EQUIPE)):
    return agendamento.consulta_json(agendamento.ler_consulta(con, consulta_id), agora)


@router.post("/consultas/{consulta_id}/cancelamento", tags=["Consultas"], summary="Cancelar consulta e liberar vaga")
def cancelar(consulta_id: int, con=BANCO, agora=Depends(relogio), ator=Depends(ATOR_EQUIPE)):
    oferta_id = agendamento.cancelar_consulta(con, consulta_id, agora, ator)
    return {"consulta": agendamento.consulta_json(agendamento.ler_consulta(con, consulta_id), agora),
            "oferta_lista_espera": ofertas.oferta_json(con, oferta_id) if oferta_id else None}


@router.post("/consultas/{consulta_id}/presenca", tags=["Consultas"], summary="Registrar presença ou falta")
def registrar_presenca(consulta_id: int, dados: PresencaIn, con=BANCO,
                       agora=Depends(relogio), ator=Depends(ATOR_EQUIPE)):
    return agendamento.registrar_presenca(con, consulta_id, dados.compareceu, agora, ator)


@router.post("/confirmacoes/{token}", tags=["Paciente"], summary="Confirmar ou cancelar consulta pelo link")
def responder_lembrete(token: str, dados: RespostaLembreteIn, con=BANCO, agora=Depends(relogio)):
    return agendamento.responder_pelo_link(con, token, dados.acao, agora)


@router.get("/confirmacoes/{token}", tags=["Paciente"], summary="Dados mínimos da consulta para a tela do link")
def ver_link(token: str, con=BANCO, agora=Depends(relogio)):
    return agendamento.dados_do_link(con, token)
