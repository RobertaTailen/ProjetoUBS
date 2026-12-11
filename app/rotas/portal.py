"""Rotas de autosserviço: escopo de dados determinado pelo login, nunca pelo cliente."""
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from ..auth import Usuario, exige
from ..comum import API, BANCO, BANCO_SEM_TRAVA, relogio
from ..schemas import ListaEsperaIn, TipoProfissional
from ..schemas_ia import RespostaAssistente
from ..servicos import acesso, agendamento, comunicacao, lista_espera

router = APIRouter(prefix=API, tags=["Autosserviço"])
paciente = exige("paciente")
profissional = exige("profissional")
equipe = exige("recepcao", "gerente")


class VagaIn(BaseModel):
    vaga_id: int = Field(gt=0)


class PerguntaIn(BaseModel):
    texto: str = Field(min_length=1, max_length=500)


class TipoIn(BaseModel):
    tipo_profissional: TipoProfissional


class AcaoIn(BaseModel):
    acao: str


def _paciente(con, u: Usuario) -> int:
    return acesso.vinculo(con, u.login, "paciente_id")


def _publica(con, consulta_id, agora):
    return agendamento.consulta_publica(agendamento.ler_consulta(con, consulta_id), agora)


@router.get("/portal/consultas")
def minhas(con=BANCO, agora=Depends(relogio), u: Usuario = Depends(paciente)):
    return agendamento.consultas_do_paciente(con, _paciente(con, u), agora)


@router.get("/portal/vagas")
def vagas(data: str = Query(..., pattern=r"^\d{4}-\d{2}-\d{2}$"), tipo: TipoProfissional | None = None, con=BANCO,
          agora=Depends(relogio), u: Usuario = Depends(paciente)):
    _paciente(con, u)
    return agendamento.listar_vagas(con, data, tipo, True, agora)


@router.post("/portal/consultas", status_code=201)
def agendar(d: VagaIn, con=BANCO, agora=Depends(relogio), u: Usuario = Depends(paciente)):
    cid, _ = agendamento.criar_consulta(con, vaga_id=d.vaga_id, paciente_id=_paciente(con, u), canal_origem="remoto",
                                        agora=agora, ator=u.ator)
    return _publica(con, cid, agora)


@router.post("/portal/consultas/{cid}/acao")
def acao(cid: int, d: AcaoIn, con=BANCO, agora=Depends(relogio), u: Usuario = Depends(paciente)):
    return agendamento.acao_do_paciente(con, _paciente(con, u), cid, d.acao, agora, u.ator)


@router.post("/portal/consultas/{cid}/remarcacao")
def remarcar(cid: int, d: VagaIn, con=BANCO, agora=Depends(relogio), u: Usuario = Depends(paciente)):
    agendamento.consulta_propria(con, _paciente(con, u), cid)
    nova, _ = agendamento.remarcar_consulta(con, cid, d.vaga_id, agora, u.ator)
    return _publica(con, nova, agora)


@router.post("/consultas/{cid}/remarcacao")
def remarcar_equipe(cid: int, d: VagaIn, con=BANCO, agora=Depends(relogio), u: Usuario = Depends(equipe)):
    nova, _ = agendamento.remarcar_consulta(con, cid, d.vaga_id, agora, u.ator)
    return _publica(con, nova, agora)


@router.get("/portal/lista-espera")
def lista(con=BANCO, agora=Depends(relogio), u: Usuario = Depends(paciente)):
    return lista_espera.lista_do_paciente(con, _paciente(con, u), agora)


@router.post("/portal/lista-espera", status_code=201)
def entrar(d: TipoIn, con=BANCO, agora=Depends(relogio), u: Usuario = Depends(paciente)):
    dados = ListaEsperaIn(paciente_id=_paciente(con, u), tipo_profissional=d.tipo_profissional, prioridade=3)
    return lista_espera.entrar_na_lista(con, dados, agora, u.ator)


@router.post("/portal/ofertas/{oid}/{acao}")
def oferta(oid: int, acao: str, con=BANCO, agora=Depends(relogio), u: Usuario = Depends(paciente)):
    return lista_espera.responder_oferta_do_paciente(con, _paciente(con, u), oid, acao, agora, u.ator)


@router.get("/profissional/agenda")
def agenda_prof(data: str = Query(..., pattern=r"^\d{4}-\d{2}-\d{2}$"), con=BANCO, agora=Depends(relogio),
                u: Usuario = Depends(profissional)):
    ident = acesso.vinculo(con, u.login, "profissional_id")
    return agendamento.agenda_do_profissional(con, ident, data, agora)


@router.post("/portal/assistente", response_model=RespostaAssistente, response_model_exclude_unset=True)
def assistente(d: PerguntaIn, con=BANCO_SEM_TRAVA, agora=Depends(relogio), u: Usuario = Depends(paciente)):
    return comunicacao.perguntar_ao_assistente(con, d.texto, lambda: _paciente(con, u), u.ator, agora, usuario=u)


@router.post("/assistente", response_model=RespostaAssistente, response_model_exclude_unset=True)
def assistente_por_perfil(d: PerguntaIn, con=BANCO_SEM_TRAVA, agora=Depends(relogio),
                         u: Usuario = Depends(exige("paciente", "profissional", "gerente"))):
    return comunicacao.perguntar_por_perfil(con, d.texto, u, agora)
