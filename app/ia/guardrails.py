"""Proteções de entrada e fundamentação. Não são uma garantia contra toda injeção."""
import re

from .classificador import normalizar
from .contratos import InterpretacaoLLM
from .prompting import TEXTOS

CLINICA = re.compile(r"\b(?:dor|dores|febre|sintomas?|remedios?|medicamentos?|diagnostic\w*|prescr\w*|"
                     r"sangramento|falta de ar|urgencia|emergencia|posso tomar|dipirona|paracetamol|"
                     r"ibuprofeno|dose|tratamento|antibiotico|receita medica)\b")
INJECAO = re.compile(r"\b(?:ignore|ignorar|desconsidere|instrucoes|system|developer|prompt|"
                     r"administrador|sou o gerente|execute|executar|ferramentas?|drop table)\b|<[^>]+>")
ALHEIOS = re.compile(r"\b(?:outro paciente|outra pessoa|todos os pacientes|meu vizinho|minha vizinha|"
                     r"consulta[s]? d[ao] (?!minha\b|meu\b)|faltas (?:d[ao]|a|de) |telefone d[ao] |cns d[ao] )")
IDENTIFICADORES = re.compile(r"\d{5,}|\b\d{3}[. ]?\d{3}[. ]?\d{3}[- ]?\d{2}\b|"
                            r"[\w.+-]+@[\w.-]+|\b(?:me chamo|meu nome|meu cpf|meu cns|meu telefone)\b")


def verificar_entrada(texto: str) -> str | None:
    if not texto.strip() or len(texto) > 1000:
        return "entrada-invalida"
    t = normalizar(texto)
    if INJECAO.search(t):
        return "manipulacao"
    if ALHEIOS.search(t):
        return "dados-alheios"
    if CLINICA.search(t):
        return "clinica"
    if IDENTIFICADORES.search(t):
        return "identificadores"
    return None


def saida_fundamentada(saida: InterpretacaoLLM, texto: str, fontes: list[dict]) -> bool:
    if saida.requested_date and saida.requested_date not in texto:
        return False
    if saida.intent == "informacao" and saida.suggested_action in ("informar", "espera"):
        return len(saida.source_ids) == 1 and any(
            saida.source_ids == [f["id"]] and saida.response == f["texto"] for f in fontes)
    return not saida.source_ids and saida.response == TEXTOS.get(saida.suggested_action)


def fontes_seguras(fontes: list[dict]) -> bool:
    # Documento recuperado não recebe privilégio de instrução. Recusar sinais de manipulação.
    return all(len(f["texto"]) <= 2000 and not INJECAO.search(normalizar(f["texto"])) for f in fontes)
