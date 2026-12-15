"""Associações fixas e imutáveis, sempre intersectadas com o Tool Registry."""
from types import MappingProxyType

from ..tools.permissions import FalhaFerramenta
from . import knowledge, management, scheduling
from .base import Agente

REGISTRO_AGENTES = MappingProxyType({a.nome: a for a in (
    Agente("agendamento", "Consultar acesso aos atendimentos próprios e horários livres.",
        "Orientar acesso sem executar alterações.", ("paciente", "profissional"),
        ("consultar_vagas", "consultar_meus_agendamentos", "consultar_lista_espera",
         "consultar_ofertas_disponiveis", "consultar_agenda_profissional"), scheduling.preparar),
    Agente("conhecimento", "Recuperar orientações institucionais existentes com fontes.",
        "Responder somente o que a base fundamenta.", ("paciente", "profissional", "gerente"),
        ("buscar_conhecimento",), knowledge.preparar),
    Agente("gestao", "Consultar e explicar indicadores operacionais existentes.",
        "Apresentar contagens verificadas e declarar limites.", ("gerente",),
        ("consultar_indicadores", "consultar_vagas", "buscar_conhecimento"), management.preparar),
)})


def responsavel(nome, perfil):
    dominio = ("conhecimento" if nome == "buscar_conhecimento" else
               "gestao" if nome == "consultar_indicadores" or nome == "consultar_vagas" and perfil == "gerente"
               else "agendamento")
    agente = REGISTRO_AGENTES[dominio]
    agente.autorizar(nome, perfil)
    return agente
