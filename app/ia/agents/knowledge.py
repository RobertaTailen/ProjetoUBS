"""Normalização lexical explícita, sem criar fatos ou reduzir limiar da recuperação."""
import re

from ..parametros import extrair
from .scheduling import Preparacao


def preparar(nome, texto, agora):
    # T05: singular/plural do mesmo termo administrativo, mantendo fonte e limiar anteriores.
    pergunta = re.sub(r"\bdocumento\b", "documentos", texto, flags=re.IGNORECASE)
    return Preparacao(extrair(nome, pergunta, agora))
