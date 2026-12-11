from fastapi import APIRouter, Depends, Header, Query

from ..comum import API, BANCO, relogio
from ..schemas import ConclusaoTarefaIn, MensagemRecebidaIn
from ..servicos import comunicacao
from .dependencias import ATOR_CANAL, ATOR_EQUIPE, ATOR_JOB, SO_EQUIPE

router = APIRouter(prefix=API)


@router.post("/jobs/lembretes", tags=["Lembretes"], summary="Processar lembretes vencidos e ofertas expiradas")
def processar_lembretes(con=BANCO, agora=Depends(relogio), ator=Depends(ATOR_JOB)):
    """Registra lembretes vencidos no ambiente de teste; não envia mensagens."""
    return comunicacao.processar_lembretes(con, agora, ator)


@router.get("/lembretes", tags=["Lembretes"], summary="Lembretes de uma consulta")
def listar_lembretes(consulta_id: int, con=BANCO, _u=Depends(SO_EQUIPE)):
    return comunicacao.listar_lembretes(con, consulta_id)


@router.post("/mensagens/recebidas", tags=["IA e tarefas"],
             summary="Interpretar resposta do paciente ou abrir tarefa para a recepção")
def mensagem_recebida(dados: MensagemRecebidaIn, con=BANCO, agora=Depends(relogio), ator=Depends(ATOR_CANAL),
                      idempotency_key: str | None = Header(None, max_length=200,
                                                           description="Identificador da mensagem no provedor")):
    """Recebe respostas no ambiente de teste; não há conexão com provedor de mensagens."""
    return comunicacao.receber_mensagem(con, dados, agora, ator, idempotency_key)


@router.get("/tarefas", tags=["IA e tarefas"], summary="Consultar tarefas da recepção")
def listar_tarefas(status: str = Query("ABERTA", pattern="^(ABERTA|CONCLUIDA)$"), con=BANCO,
                   agora=Depends(relogio), _u=Depends(SO_EQUIPE)):
    return comunicacao.listar_tarefas(con, status)


@router.post("/tarefas/{tarefa_id}/conclusao", tags=["IA e tarefas"], summary="Registrar resultado do contato")
def concluir_tarefa(tarefa_id: int, dados: ConclusaoTarefaIn, con=BANCO, agora=Depends(relogio),
                    ator=Depends(ATOR_EQUIPE)):
    return comunicacao.concluir_tarefa(con, tarefa_id, dados, agora, ator)
