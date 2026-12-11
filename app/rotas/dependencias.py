"""Quem pode chamar cada grupo de rotas."""
from fastapi import Depends

from ..auth import Usuario, exige


def ator_de(*perfis: str):
    """Dependência que exige um dos perfis e devolve o ator para a auditoria (RF-060)."""
    dep = exige(*perfis)

    def _ator(usuario: Usuario = Depends(dep)) -> str:
        return usuario.ator
    return _ator


EQUIPE = ("recepcao", "gerente")
ATOR_EQUIPE, ATOR_GERENTE = ator_de(*EQUIPE), ator_de("gerente")
ATOR_JOB = ator_de("gerente", "integracao")
ATOR_CANAL = ator_de("gerente", "integracao")  # o provedor de WhatsApp chama com o perfil integracao
SO_EQUIPE, SO_GERENTE, GERENTE_OU_ACS = exige(*EQUIPE), exige("gerente"), exige("gerente", "acs")
