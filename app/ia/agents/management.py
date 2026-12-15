"""Indicadores limitados ao contrato existente, sem previsão ou decomposição inventada."""
import re

from ..classificador import normalizar
from ..parametros import Esclarecer, extrair
from .scheduling import Preparacao


class Limitacao(Esclarecer):
    pass


INDISPONIVEL = re.compile(r"\b(?:reaproveitad\w*|realizados?|previs\w*|predi\w*|maior quantidade|quais periodos|por periodo|por profissional|por turno)\b")


def preparar(nome, texto, agora):
    if nome == "consultar_indicadores" and INDISPONIVEL.search(normalizar(texto)):
        raise Limitacao("Este resumo não oferece esse detalhamento. Consulte o painel convencional ou a recepção. Não produzo previsões.")
    return Preparacao(extrair(nome, texto, agora))
