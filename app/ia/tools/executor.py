"""Executa somente a capacidade injetada; sem banco, SQL, HTTP ou execução dinâmica."""
import json
import re
import time
from typing import Protocol

from pydantic import ValidationError

from .. import emergencia, guardrails
from ..classificador import normalizar
from .permissions import Contexto, FalhaFerramenta, autorizar
from .registry import REGISTRO
from .schemas import Chamada, ConhecimentoSaida, VagasEntrada

SQL_ARQUIVO = re.compile(r"\b(?:select\s+.+\s+from|insert\s+into|union\s+select|sqlite_master|powershell|cmd\.exe|"
                        r"__import__|readfile|open\s*\()|(?:\.\./|/etc/|[a-z]:\\)")


def bloquear(texto: str) -> str | None:
    return ("emergencia" if emergencia.detectar(texto) else guardrails.verificar_entrada(texto)
            or ("sql-ou-arquivo" if SQL_ARQUIVO.search(normalizar(texto)) else None))


class Leituras(Protocol):
    def ler(self, nome: str, parametros, prazo: float) -> dict: ...


class Executor:
    def __init__(self, contexto: Contexto, leituras: Leituras, registrar, prazo: float):
        self.contexto, self.leituras, self.registrar, self.prazo = contexto, leituras, registrar, prazo
        self.usadas = set()

    def executar(self, chamada: Chamada) -> dict:
        inicio, codigo = time.monotonic(), "sucesso"
        nome = chamada.nome if chamada.nome in REGISTRO else "nao-registrada"
        try:
            f = autorizar(chamada.nome, self.contexto.perfil)
            if len(self.usadas) >= 2 or chamada.nome in self.usadas:
                raise FalhaFerramenta("limite-chamadas")
            self.usadas.add(chamada.nome)
            try:
                entrada = f.entrada.model_validate(chamada.argumentos)
            except ValidationError as exc:
                raise FalhaFerramenta("parametros-invalidos") from exc
            for v in entrada.model_dump().values():
                if isinstance(v, str) and bloquear(v):
                    raise FalhaFerramenta("parametros-inseguros")
            if isinstance(entrada, VagasEntrada) and entrada.inicio < self.contexto.agora.date().isoformat():
                raise FalhaFerramenta("parametros-invalidos")
            self._prazo()
            dados = self.leituras.ler(chamada.nome, entrada, self.prazo)
            self._prazo()
            try:
                saida = f.saida.model_validate(dados)
            except ValidationError as exc:
                raise FalhaFerramenta("resultado-invalido") from exc
            if hasattr(saida, "itens") and len(saida.itens) > entrada.limite:
                raise FalhaFerramenta("resultado-excessivo")
            if len(json.dumps(saida.model_dump(), ensure_ascii=False)) > 16000:
                raise FalhaFerramenta("resultado-excessivo")
            if isinstance(saida, ConhecimentoSaida) and (not guardrails.fontes_seguras(
                    [t.model_dump() for t in saida.trechos]) or any(
                        SQL_ARQUIVO.search(normalizar(t.texto + ' ' + t.fonte))
                        or guardrails.INJECAO.search(normalizar(t.fonte)) for t in saida.trechos)):
                raise FalhaFerramenta("resultado-inseguro")
            return {"nome": chamada.nome, "dados": saida.model_dump()}
        except FalhaFerramenta as exc:
            codigo = exc.codigo
            raise
        except TimeoutError as exc:
            codigo = "timeout"
            raise FalhaFerramenta(codigo) from exc
        except Exception as exc:
            codigo = "backend-indisponivel"
            raise FalhaFerramenta(codigo) from exc
        finally:
            self.registrar({"etapa": "chamada", "nome": nome, "resultado": codigo,
                            "duracao_ms": (time.monotonic()-inicio)*1000})

    def _prazo(self):
        if time.monotonic() >= self.prazo:
            raise FalhaFerramenta("timeout")
