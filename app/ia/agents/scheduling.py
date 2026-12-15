"""Parâmetros de acesso ao atendimento; recortes só sobre snapshots completos."""
import re
from dataclasses import dataclass

from ..classificador import normalizar
from ..parametros import Esclarecer, extrair, periodo, referencia
from ..tools.schemas import Periodo


@dataclass(frozen=True)
class Preparacao:
    argumentos: dict
    filtro: Periodo | None = None
    proxima: bool = False
    fonte_permitida: bool = True


DATAS = re.compile(r"\b(?:hoje|amanha|proxima semana|proximo mes|proxim[ao] (?:segunda|terca|quarta|quinta|sexta|sabado|domingo)(?:-feira)?)\b|\b\d{4}-\d{2}-\d{2}\b")


def preparar(nome, texto, agora):
    t = normalizar(texto)
    proxima = nome == "consultar_meus_agendamentos" and bool(re.search(r"\bproxima\b", t))
    if nome != "consultar_meus_agendamentos" or not DATAS.search(t):
        return Preparacao(extrair(nome, texto, agora), proxima=proxima)
    inicio, fim = periodo(texto, agora)
    filtro = Periodo(inicio=inicio, fim=fim)
    if inicio < referencia(agora).isoformat():
        raise Esclarecer("Consulte Minhas consultas para filtrar o histórico por data.")
    # Só a expressão temporal suportada é removida. Tipo/turno/situação continuam validados.
    restante = DATAS.sub("", t)
    if re.search(r"\b(?:historico|anteriores|passadas)\b", restante):
        raise Esclarecer("Consulte Minhas consultas para filtrar o histórico por data.")
    return Preparacao(extrair(nome, restante, agora), filtro, proxima)


def recortar(resultado, filtro, proxima=False):
    if filtro is None and not proxima:
        return resultado
    if resultado["dados"]["mais_resultados"]:
        raise Esclarecer("Há mais consultas do que este resumo permite verificar. Use Minhas consultas para conferir a data.")
    dados = resultado["dados"]
    itens = [i for i in dados["itens"] if filtro is None or filtro.inicio <= i["inicio"][:10] <= filtro.fim]
    if proxima:
        itens = sorted(itens, key=lambda i: i["inicio"])[:1]
    return {**resultado, "dados": {**dados, "itens": itens}}
