"""Adaptação sem duplicar ferramentas; sessão autenticada e limites por conexão."""
import hashlib
import json
import threading
import time

from ..comum import relogio
from ..ia.tools.executor import Executor
from ..ia.tools.permissions import Contexto, FalhaFerramenta
from ..ia.tools.registry import REGISTRO
from ..ia.tools.schemas import Chamada
from ..servicos.ferramentas_ia import LeiturasControladas
from ..servicos import mcp_local as backend
from .config import carregar


class Adaptador:
    def __init__(self, token, config=None):
        self.config = config or carregar()
        self._token = token
        self.usuario = backend.identidade(token)
        self._usadas, self._quantidade = set(), 0
        self._trava = threading.Lock()
        self._protocolo = None
        self._conectado = False
        backend.registrar(self.usuario,{"etapa":"inicializacao","resultado":"sucesso"})

    def validar(self):
        carregar()  # repetir caminho, isolamento e ativação
        atual = backend.identidade(self._token)
        if atual != self.usuario:
            raise FalhaFerramenta("token-invalido")
        return atual

    def conectar(self, protocolo):
        self.validar()
        self._protocolo = protocolo
        if not self._conectado:
            backend.registrar(self.usuario,{"etapa":"conexao","resultado":"sucesso","protocolo":protocolo})
            self._conectado = True

    def listar(self):
        self.validar()
        backend.registrar(self.usuario,{"etapa":"descoberta","resultado":"sucesso","protocolo":self._protocolo})
        return [f for f in REGISTRO.values() if self.usuario.perfil in f.perfis]

    def chamar(self, nome, argumentos, protocolo=None):
        inicio = time.monotonic()
        codigo, dados = "erro-interno", None
        conhecido = nome if nome in REGISTRO else "nao-registrada"
        if not self._trava.acquire(blocking=False):
            backend.registrar(self.usuario,{"etapa":"chamada","nome":conhecido,
                "resultado":"limite-concorrencia","duracao_ms":0})
            return None,"limite-concorrencia"
        try:
            self._quantidade += 1
            if self._quantidade > self.config.max_chamadas:
                raise FalhaFerramenta("limite-chamadas")
            self.validar()
            if protocolo is not None:
                self.conectar(protocolo)
            try:
                chamada = Chamada.model_validate({"nome":nome,"argumentos":argumentos})
            except ValueError as exc:
                raise FalhaFerramenta("parametros-invalidos") from exc
            digest = hashlib.sha256(json.dumps(chamada.model_dump(),sort_keys=True).encode()).digest()
            if digest in self._usadas:
                raise FalhaFerramenta("chamada-repetida")
            self._usadas.add(digest)
            eventos = []
            agora = relogio()
            executor = Executor(Contexto(self.usuario.perfil,agora),LeiturasControladas(self.usuario,agora),
                                eventos.append,inicio+self.config.timeout_s)
            dados = executor.executar(chamada)["dados"]
            codigo = "sucesso"
        except FalhaFerramenta as exc:
            codigo = exc.codigo if exc.codigo in backend.CODIGOS else "erro-interno"
        except Exception:
            codigo = "backend-indisponivel"
        finally:
            try:
                backend.registrar(self.usuario,{"etapa":"chamada","nome":conhecido,"resultado":codigo,
                    "duracao_ms":(time.monotonic()-inicio)*1000,"protocolo":self._protocolo})
            finally:
                self._trava.release()
        return dados if codigo == "sucesso" else None,codigo

    def encerrar(self):
        backend.registrar(self.usuario,{"etapa":"encerramento","resultado":"sucesso","protocolo":self._protocolo})
