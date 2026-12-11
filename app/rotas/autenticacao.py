from fastapi import APIRouter, Depends

from ..auth import Usuario, usuario_atual
from ..comum import API, BANCO_SEM_TRAVA, relogio
from ..schemas import LoginIn
from ..servicos import acesso

router = APIRouter(prefix=API, tags=["Autenticação"])


@router.post("/auth/login", summary="Autenticar usuário")
def login(dados: LoginIn, con=BANCO_SEM_TRAVA, agora=Depends(relogio)):
    # AU-04: o hash da senha (lento de propósito) é calculado SEM trava de escrita no banco.
    return acesso.autenticar(con, dados, agora)


@router.get("/auth/eu", summary="Quem está logado")
def eu(usuario: Usuario = Depends(usuario_atual)):
    return {"login": usuario.login, "perfil": usuario.perfil}
