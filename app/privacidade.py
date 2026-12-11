"""Configuração extensível; nenhum job de exclusão ou política de produção é ativado."""
import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Privacidade:
    armazenar_texto: bool = True
    retencao_texto_dias_proposta: int | None = None
    base_legal: str = "pendente-dpo"
    exclusao_automatica: bool = False


def configuracao() -> Privacidade:
    proposta = os.getenv("AGENDAUBS_RETENCAO_TEXTO_DIAS_PROPOSTA", "")
    dias = int(proposta) if proposta else None
    if dias is not None and dias < 1:
        raise ValueError("Prazo proposto deve ser positivo; aprovação do DPO continua pendente")
    return Privacidade(os.getenv("AGENDAUBS_ARMAZENAR_TEXTO", "1") == "1", dias)


def texto_para_registro(texto: str) -> str:
    return texto if configuracao().armazenar_texto else "[texto não retido por configuração]"
