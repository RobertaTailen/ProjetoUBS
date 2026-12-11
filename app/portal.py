"""Rotas de autosserviço: escopo de dados determinado pelo login, nunca pelo cliente."""
import logging
import sqlite3
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from . import emergencia, regras as R
from .auth import Usuario, exige
from .main import (ErroNegocio, BANCO, BANCO_SEM_TRAVA, criar_tarefa, relogio, CONSULTA_SQL, consulta_json, ler_consulta,
                   obter, criar_consulta, cancelar_consulta, confirmar_consulta, fechar_tarefas_da_consulta,
                   auditar, dt, listar_vagas, entrar_lista, aceitar_oferta, recusar_oferta)
from .schemas import TipoProfissional, ListaEsperaIn
from .assistente import orientar, responder_historico

router = APIRouter(prefix='/api/v1', tags=['Autosserviço'])
paciente = exige('paciente')
profissional = exige('profissional')
equipe = exige('recepcao', 'gerente')

class VagaIn(BaseModel):
    vaga_id: int = Field(gt=0)
class PerguntaIn(BaseModel):
    texto: str = Field(min_length=1, max_length=500)
class TipoIn(BaseModel):
    tipo_profissional: TipoProfissional
class AcaoIn(BaseModel):
    acao: str


def vinculo(con, u, campo):
    row = con.execute('SELECT paciente_id, profissional_id FROM vinculos_usuario WHERE login=?', (u.login,)).fetchone()
    if not row or row[campo] is None:
        raise ErroNegocio(403, 'sem-vinculo', 'Acesso não vinculado', 'Procure a recepção.')
    return row[campo]


def propria(con, u, cid):
    c = ler_consulta(con, cid)
    if c['paciente_id'] != vinculo(con,u,'paciente_id'):
        raise ErroNegocio(404,'consulta-nao-encontrada','Consulta não encontrada','Consulta indisponível.')
    return c


def publico(c, agora):
    d = consulta_json(c, agora)
    d.pop('token',None)
    return d


def remarcar_consulta(con, cid, vaga_id, agora, ator):
    """Transação única: falha na nova reserva desfaz o cancelamento original."""
    c = ler_consulta(con,cid)
    if c['status'] not in R.ATIVOS or dt(c['inicio']) <= agora:
        raise ErroNegocio(409,'consulta-inativa','Consulta indisponível','Só consultas futuras e ativas podem ser remarcadas.')
    v = obter(con,'vagas',vaga_id,'vaga')
    p = obter(con,'profissionais',v['profissional_id'],'profissional')
    if vaga_id == c['vaga_id'] or p['tipo'] != c['tipo_profissional']:
        raise ErroNegocio(422,'vaga-incompativel','Vaga incompatível','Escolha outro horário do mesmo tipo de atendimento.')
    oferta = cancelar_consulta(con,cid,agora,ator,'remarcou')
    nova,_ = criar_consulta(con,vaga_id=vaga_id,paciente_id=c['paciente_id'],canal_origem='remoto' if ator.startswith('paciente:') else 'recepcao',agora=agora,ator=ator)
    fechar_tarefas_da_consulta(con,cid,agora,ator,'remarcou')
    auditar(con,agora,ator,'REMARCAR','consulta',nova,f'consulta_anterior={cid}')
    return nova,oferta

@router.get('/portal/consultas')
def minhas(con=BANCO,agora=Depends(relogio),u:Usuario=Depends(paciente)):
    rows=con.execute(CONSULTA_SQL+' WHERE c.paciente_id=? ORDER BY v.inicio DESC',(vinculo(con,u,'paciente_id'),)).fetchall()
    return [publico(c,agora) for c in rows]

@router.get('/portal/vagas')
def vagas(data:str=Query(...,pattern=r'^\d{4}-\d{2}-\d{2}$'),tipo:TipoProfissional|None=None,con=BANCO,agora=Depends(relogio),u:Usuario=Depends(paciente)):
    vinculo(con,u,'paciente_id')
    return listar_vagas(data,tipo,True,con,agora,u)

@router.post('/portal/consultas',status_code=201)
def agendar(d:VagaIn,con=BANCO,agora=Depends(relogio),u:Usuario=Depends(paciente)):
    cid,_=criar_consulta(con,vaga_id=d.vaga_id,paciente_id=vinculo(con,u,'paciente_id'),canal_origem='remoto',agora=agora,ator=u.ator)
    return publico(ler_consulta(con,cid),agora)

@router.post('/portal/consultas/{cid}/acao')
def acao(cid:int,d:AcaoIn,con=BANCO,agora=Depends(relogio),u:Usuario=Depends(paciente)):
    c=propria(con,u,cid)
    if dt(c['inicio'])<=agora or d.acao not in ('confirmar','cancelar'):
        raise ErroNegocio(422,'acao-invalida','Ação indisponível','Escolha uma consulta futura e uma ação válida.')
    if d.acao=='confirmar':
        if not confirmar_consulta(con,cid,agora,u.ator):
            raise ErroNegocio(409,'consulta-inativa','Consulta indisponível','Não pode confirmar.')
    else: cancelar_consulta(con,cid,agora,u.ator)
    fechar_tarefas_da_consulta(con,cid,agora,u.ator,'confirmou' if d.acao=='confirmar' else 'cancelou')
    return publico(ler_consulta(con,cid),agora)

@router.post('/portal/consultas/{cid}/remarcacao')
def remarcar(cid:int,d:VagaIn,con=BANCO,agora=Depends(relogio),u:Usuario=Depends(paciente)):
    propria(con,u,cid)
    nova,_=remarcar_consulta(con,cid,d.vaga_id,agora,u.ator)
    return publico(ler_consulta(con,nova),agora)

@router.post('/consultas/{cid}/remarcacao')
def remarcar_equipe(cid:int,d:VagaIn,con=BANCO,agora=Depends(relogio),u:Usuario=Depends(equipe)):
    nova,_=remarcar_consulta(con,cid,d.vaga_id,agora,u.ator)
    return publico(ler_consulta(con,nova),agora)

@router.get('/portal/lista-espera')
def lista(con=BANCO,agora=Depends(relogio),u:Usuario=Depends(paciente)):
    pid=vinculo(con,u,'paciente_id')
    return [dict(r) for r in con.execute('''SELECT le.id,le.tipo_profissional,le.status,o.id AS oferta_id,o.expira_em,v.inicio
        FROM lista_espera le LEFT JOIN ofertas o ON o.lista_espera_id=le.id AND o.status='PENDENTE' AND o.expira_em>?
        LEFT JOIN vagas v ON v.id=o.vaga_id WHERE le.paciente_id=? AND le.status IN ('AGUARDANDO','OFERTADO')''',(agora.isoformat(),pid))]

@router.post('/portal/lista-espera',status_code=201)
def entrar(d:TipoIn,con=BANCO,agora=Depends(relogio),u:Usuario=Depends(paciente)):
    return entrar_lista(ListaEsperaIn(paciente_id=vinculo(con,u,'paciente_id'),tipo_profissional=d.tipo_profissional,prioridade=3),con,agora,u.ator)

@router.post('/portal/ofertas/{oid}/{acao}')
def oferta(oid:int,acao:str,con=BANCO,agora=Depends(relogio),u:Usuario=Depends(paciente)):
    row=con.execute('SELECT le.paciente_id FROM ofertas o JOIN lista_espera le ON le.id=o.lista_espera_id WHERE o.id=?',(oid,)).fetchone()
    if not row or row['paciente_id']!=vinculo(con,u,'paciente_id'):
        raise ErroNegocio(404,'oferta-nao-encontrada','Oferta indisponível','Oferta não encontrada.')
    if acao=='aceite':
        r=aceitar_oferta(oid,con,agora,u.ator);r.pop('token',None);return r
    if acao=='recusa':
        recusar_oferta(oid,con,agora,u.ator);return {'status':'RECUSADA'}
    raise ErroNegocio(422,'acao-invalida','Ação inválida','Use aceite ou recusa.')

@router.get('/profissional/agenda')
def agenda_prof(data:str=Query(...,pattern=r'^\d{4}-\d{2}-\d{2}$'),con=BANCO,agora=Depends(relogio),u:Usuario=Depends(profissional)):
    ident=vinculo(con,u,'profissional_id')
    return [publico(c,agora) for c in con.execute(CONSULTA_SQL+' WHERE v.profissional_id=? AND substr(v.inicio,1,10)=? ORDER BY v.inicio',(ident,data))]

def _orientar_urgencia(con, u, agora, risco):
    """AU-11: a orientação de socorro é entregue mesmo que o banco esteja indisponível."""
    avisada = True
    try:
        pid = vinculo(con, u, 'paciente_id')
        criar_tarefa(con, agora, consulta_id=None, paciente_id=pid, tipo='URGENTE',
                     motivo=f'Possível {emergencia.NOME_RISCO[risco]} (assistente do portal). Ligar agora.')
        auditar(con, agora, u.ator, 'ASSISTENTE_URGENCIA', 'paciente', pid, f'categoria={risco}')
        con.commit()
    except sqlite3.Error:
        logging.getLogger('agendaubs').exception('Não foi possível registrar a tarefa urgente')
        con.rollback()
        avisada = False
    return {'resposta': emergencia.orientacao(risco, avisada), 'acao': None,
            'fontes': ['SAMU 192', 'CVV 188'], 'modo': 'emergencia'}


@router.post('/portal/assistente')
def assistente(d:PerguntaIn,con=BANCO_SEM_TRAVA,agora=Depends(relogio),u:Usuario=Depends(paciente)):
    risco=emergencia.detectar(d.texto)
    if risco:
        return _orientar_urgencia(con,u,agora,risco)
    orientacao=orientar(d.texto)
    if orientacao['modo']=='seguranca':
        return orientacao
    resposta=responder_historico(d.texto,con,vinculo(con,u,'paciente_id'),agora)
    return resposta if resposta is not None else orientacao
