"""HTTP local sem SDK, proxy, redirecionamento, repetição ou carregamento de modelo."""
import json
import socket
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from ..config import ConfigIA
from ..excecoes import FalhaProvedor
from .base import Disponibilidade, Geracao

MAX_RESPOSTA = 65536
_GERACOES = threading.BoundedSemaphore(1)


class _SemRedirecionamento(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class LMStudio:
    nome = "lmstudio"

    def __init__(self, config: ConfigIA):
        self.config = config
        self.modelo = config.modelo
        self._http = build_opener(ProxyHandler({}), _SemRedirecionamento())

    def _json(self, url: str, corpo=None, timeout=None, prazo=None):
        # Compartilhado entre interpretação e ferramentas: uma geração local por processo.
        if corpo is None:
            return self._json_direto(url, corpo, timeout, prazo)
        if not _GERACOES.acquire(blocking=False):
            raise FalhaProvedor("limite-concorrencia")
        try:
            return self._json_direto(url, corpo, timeout, prazo)
        finally:
            _GERACOES.release()

    def _json_direto(self, url, corpo=None, timeout=None, prazo=None):
        dados = json.dumps(corpo, ensure_ascii=False).encode() if corpo is not None else None
        pedido = Request(url, data=dados, headers={"Content-Type": "application/json"})
        limite = timeout or self.config.timeout_s
        if prazo is not None:
            limite = min(limite, prazo - time.monotonic())
            if limite <= 0:
                raise FalhaProvedor("timeout")
        iniciou = time.monotonic()
        try:
            with self._http.open(pedido, timeout=limite) as resposta:
                partes, tamanho = [], 0
                while True:
                    parte = resposta.read1(min(8192, MAX_RESPOSTA + 1 - tamanho))
                    if time.monotonic() - iniciou > limite:
                        raise FalhaProvedor("timeout")
                    if not parte:
                        break
                    tamanho += len(parte)
                    if tamanho > MAX_RESPOSTA:
                        raise FalhaProvedor("resposta-excessiva")
                    partes.append(parte)
                return json.loads(b"".join(partes))
        except HTTPError as exc:
            raise FalhaProvedor("erro-http") from exc
        except (TimeoutError, socket.timeout) as exc:
            raise FalhaProvedor("timeout") from exc
        except URLError as exc:
            codigo = "timeout" if isinstance(exc.reason, TimeoutError) else "indisponivel"
            raise FalhaProvedor(codigo) from exc
        except (OSError, ValueError, UnicodeError) as exc:
            raise FalhaProvedor("resposta-invalida") from exc

    def disponibilidade(self, *, prazo=None) -> Disponibilidade:
        if not self.modelo:
            return Disponibilidade(False, "modelo-nao-configurado")
        raiz = self.config.base_url.removesuffix("/v1")
        # /v1/models sozinho também lista modelos descarregados: não autoriza geração.
        try:
            dados = self._json(raiz + "/api/v0/models", timeout=min(3, self.config.timeout_s), prazo=prazo)
            linhas = dados["data"]
            carregados = tuple(x["id"] for x in linhas if x.get("state") == "loaded"
                               and x.get("type") in ("llm", "vlm"))
        except (FalhaProvedor, KeyError, TypeError, AttributeError):
            try:
                dados = self._json(raiz + "/api/v1/models", timeout=min(3, self.config.timeout_s), prazo=prazo)
                carregados = tuple(i["id"] for x in dados["models"] if x.get("type") == "llm"
                                   for i in x.get("loaded_instances", []))
            except FalhaProvedor as exc:
                return Disponibilidade(False, exc.codigo if exc.codigo in ("timeout", "indisponivel")
                                       else "estado-do-modelo-indisponivel")
            except (KeyError, TypeError, AttributeError):
                return Disponibilidade(False, "estado-do-modelo-indisponivel")
        return Disponibilidade(self.modelo in carregados,
                               "pronto" if self.modelo in carregados else "modelo-nao-carregado", carregados)

    def gerar(self, mensagens: list[dict], esquema: dict) -> Geracao:
        prazo = time.monotonic() + self.config.timeout_s
        estado = self.disponibilidade(prazo=prazo)
        if not estado.disponivel:
            raise FalhaProvedor(estado.motivo)
        corpo = {"model": self.modelo, "messages": mensagens, "temperature": self.config.temperatura,
                 "max_tokens": self.config.max_tokens, "stream": False,
                 "response_format": {"type": "json_schema", "json_schema": {
                     "name": "interpretacao_administrativa", "strict": True, "schema": esquema}}}
        dados = self._json(self.config.base_url + "/chat/completions", corpo, prazo=prazo)
        try:
            escolha = dados["choices"][0]
            mensagem = escolha["message"]
            texto = mensagem["content"]
            if (escolha["finish_reason"] != "stop" or mensagem.get("tool_calls")
                    or not isinstance(texto, str) or not texto or len(texto) > 8000
                    or dados.get("model") != self.modelo):
                raise ValueError("Envelope inválido")
            uso = dados.get("usage") or {}
            tokens = [uso.get("prompt_tokens"), uso.get("completion_tokens")]
            if any(t is not None and (type(t) is not int or t < 0) for t in tokens):
                raise ValueError("Uso inválido")
            return Geracao(texto, self.modelo, *tokens)
        except (KeyError, IndexError, TypeError, AttributeError, ValueError) as exc:
            raise FalhaProvedor("resposta-invalida") from exc
