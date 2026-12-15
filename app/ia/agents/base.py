"""Agente recebe uma capacidade limitada, sem banco ou acesso ao provedor."""
from dataclasses import dataclass
from typing import Callable

from ..tools.permissions import FalhaFerramenta, autorizar
from ..tools.schemas import Chamada
from .scheduling import recortar
from .schemas import Pedido, Resultado


@dataclass(frozen=True)
class Agente:
    nome: str
    descricao: str
    objetivo: str
    perfis: tuple[str, ...]
    ferramentas: tuple[str, ...]
    preparar: Callable
    versao: str = "1"
    disponivel: bool = True

    def contrato(self):
        return {"nome": self.nome, "descricao": self.descricao, "objetivo": self.objetivo,
            "dominio": self.nome, "perfis": list(self.perfis), "ferramentas": list(self.ferramentas),
            "versao": self.versao, "disponivel": self.disponivel, "estrategia": "deterministica; seletor opcional somente no harness",
            "entrada": Pedido.model_json_schema(), "saida": Resultado.model_json_schema(),
            "limites": {"etapas_interacao": 2, "leituras_interacao": 2, "geracoes_interacao_harness": 1},
            "falha": "fallback sem resultados pessoais", "encaminhamento": "esclarecimento, fonte insuficiente ou recepção"}

    def autorizar(self, nome, perfil):
        if not self.disponivel or perfil not in self.perfis or nome not in self.ferramentas:
            raise FalhaFerramenta("sem-permissao")
        return autorizar(nome, perfil)

    def executar(self, pedido, contexto, executor):
        self.autorizar(pedido.ferramenta, contexto.perfil)
        p = self.preparar(pedido.ferramenta, pedido.texto, contexto.agora)
        resultado = executor.executar(Chamada(nome=pedido.ferramenta, argumentos=p.argumentos))
        resultado = recortar(resultado, p.filtro, p.proxima)
        if not p.fonte_permitida:
            resultado = {**resultado, "dados": {"trechos": []}}
        return Resultado(agente=self.nome, ferramenta=pedido.ferramenta,
            parametros={**p.argumentos, **({"recorte_local": p.filtro.model_dump()} if p.filtro else {}),
                        **({"proxima": True} if p.proxima else {})},
            dados=resultado["dados"], codigo="sem-fonte" if pedido.ferramenta == "buscar_conhecimento"
            and not resultado["dados"]["trechos"] else "sucesso")
