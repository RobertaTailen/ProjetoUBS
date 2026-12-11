from fastapi import APIRouter, Depends, Query, Response

from ..comum import API, BANCO, relogio
from ..schemas import PacienteIn, ProfissionalIn
from ..servicos import cadastro
from .dependencias import ATOR_EQUIPE, ATOR_GERENTE, SO_EQUIPE

router = APIRouter(prefix=API, tags=["Cadastros"])


@router.post("/pacientes", status_code=201, summary="Cadastrar paciente")
def criar_paciente(dados: PacienteIn, response: Response, con=BANCO,
                   agora=Depends(relogio), ator=Depends(ATOR_EQUIPE)):
    paciente = cadastro.criar_paciente(con, dados, agora, ator)
    response.headers["Location"] = f"{API}/pacientes/{paciente['id']}"
    return paciente


@router.get("/pacientes", summary="Buscar pacientes por nome, CNS ou CPF")
def listar_pacientes(busca: str = "", limit: int = Query(50, ge=1, le=200), con=BANCO,
                     agora=Depends(relogio), _u=Depends(SO_EQUIPE)):
    return cadastro.buscar_pacientes(con, busca, limit, agora, _u.ator)


@router.get("/pacientes/{paciente_id}", summary="Ler paciente")
def ler_paciente(paciente_id: int, con=BANCO, agora=Depends(relogio), _u=Depends(SO_EQUIPE)):
    return cadastro.ler_paciente(con, paciente_id, agora, _u.ator)


@router.post("/profissionais", status_code=201, summary="Cadastrar profissional")
def criar_profissional(dados: ProfissionalIn, con=BANCO, agora=Depends(relogio), ator=Depends(ATOR_GERENTE)):
    return cadastro.criar_profissional(con, dados, agora, ator)


@router.get("/profissionais", summary="Listar profissionais")
def listar_profissionais(con=BANCO, _u=Depends(SO_EQUIPE)):
    return cadastro.listar_profissionais(con)
