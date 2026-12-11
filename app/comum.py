"""Núcleo compartilhado: relógio, transação, erro de negócio, auditoria e leituras genéricas.

Não depende de rotas, serviços ou IA; é a base de todos eles.
"""
import logging
from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi import Depends, Request

from . import db
from .erros import ErroNegocio

log = logging.getLogger("agendaubs")
FUSO = ZoneInfo("America/Sao_Paulo")
API = "/api/v1"


def relogio() -> datetime:
    """Hora local da UBS. Os testes substituem esta dependência."""
    return datetime.now(FUSO).replace(tzinfo=None, microsecond=0)


def get_db(request: Request):
    con = db.conectar()
    try:
        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            con.execute("BEGIN IMMEDIATE")
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


# AU-01: scope="function" encerra a dependência (COMMIT ou ROLLBACK) ANTES de a resposta ser
# enviada. No escopo padrão ("request") o COMMIT acontecia depois do envio, e uma falha nele
# deixava o cliente com um "sucesso" que não existia no banco. Toda rota deve usar BANCO.
BANCO = Depends(get_db, scope="function")


def get_db_sem_trava():
    """Como get_db, mas sem reservar a escrita na entrada: o caso de uso decide quando abrir a transação."""
    con = db.conectar()
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


BANCO_SEM_TRAVA = Depends(get_db_sem_trava, scope="function")


def iso(d: datetime) -> str:
    return d.isoformat(timespec="seconds")


def dt(s: str) -> datetime:
    return datetime.fromisoformat(s)


def auditar(con, agora, ator, acao, entidade, entidade_id, detalhe=""):
    """RF-060: trilha de auditoria (ator, ação, entidade, carimbo de tempo)."""
    con.execute(
        "INSERT INTO auditoria (quando, ator, acao, entidade, entidade_id, detalhe) VALUES (?,?,?,?,?,?)",
        (iso(agora), ator, acao, entidade, entidade_id, detalhe),
    )


def auditar_leitura(con, agora, ator, paciente_id=None, origem="api"):
    """AU-14: leitura de cadastro fica registrada, sem o termo pesquisado."""
    auditar(con, agora, ator, "LER_CADASTRO", "paciente", paciente_id, f"origem={origem}")


def mascarar_telefone(tel: str) -> str:
    return f"({tel[:2]}) *****-{tel[-4:]}"


def obter(con, tabela: str, id_: int, nome: str):
    """`tabela` vem sempre de constante do código, nunca de entrada do usuário."""
    row = con.execute(f"SELECT * FROM {tabela} WHERE id = ?", (id_,)).fetchone()
    if row is None:
        raise ErroNegocio(404, f"{nome}-nao-encontrado", f"{nome.capitalize()} não encontrado",
                          f"Não existe {nome} com id {id_}.")
    return row
