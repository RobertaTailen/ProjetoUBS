"""Normalização lexical explícita, sem criar fatos ou reduzir limiar da recuperação."""
import re

from ..parametros import extrair
from ..classificador import normalizar
from .scheduling import Preparacao


def preparar(nome, texto, agora):
    # T05: singular/plural do mesmo termo administrativo, mantendo fonte e limiar anteriores.
    pergunta = re.sub(r"\bdocumento\b", "documentos", texto, flags=re.IGNORECASE)
    # Similaridade em termos genéricos como 'como funciona' não prova cobertura do tema.
    tema = bool(re.search(r"\b(?:document\w*|agend\w*|marcar|cancel\w*|confirm\w*|remarc\w*|"
        r"lista de espera|fila|antecip\w*|unidade|ubs|endereco|telefone|horarios?|funcionamento)\b",
        normalizar(pergunta)))
    return Preparacao(extrair(nome, pergunta, agora), fonte_permitida=tema)
