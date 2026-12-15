"""Duas responsabilidades no máximo, prazo e executor compartilhados; sem recursão."""
import re
import time

from ...schemas_ia import RespostaAssistente
from .. import emergencia, routing
from ..agents.management import Limitacao
from ..agents.registry import responsavel
from ..agents.schemas import Pedido
from ..classificador import normalizar
from ..excecoes import FalhaProvedor
from ..parametros import Esclarecer
from ..tools.executor import Executor, bloquear
from ..tools.flow import FALLBACK
from ..tools.permissions import FalhaFerramenta
from ..tools.render import montar
from ..tools.registry import REGISTRO
from .context import Execucao
from .policies import decidir, partes

VERSAO = "orquestrador-v1"
CODIGOS_FALHA = frozenset({"timeout", "sem-permissao", "entrada-bloqueada", "resultado-inseguro",
    "resultado-invalido", "resultado-excessivo", "parametros-invalidos", "parametros-inseguros",
    "backend-indisponivel", "limite-chamadas", "limite-concorrencia", "indisponivel", "erro-http",
    "modelo-nao-carregado", "resposta-invalida"})


def executar(texto, contexto, leituras, registrar, seletor=None, *, origem="uso_local"):
    inicio = time.monotonic()
    execucao = Execucao(contexto)
    e = {"versao": VERSAO, "origem": origem, "codigo": "esclarecimento", "agentes": [],
         "candidatas": [], "ferramentas": [], "etapas": [], "chamadas_modelo": 0,
         "modelo_por_agente": {},
         "fallback": False, "bloqueio": False, "humano": False, "colaboracao": False,
         "concluida": False, "estado": "recebida"}
    try:
        risco = emergencia.detectar(texto)
        if risco:
            e.update(codigo="emergencia", bloqueio=True, estado="interrompida")
            return {"resposta": emergencia.orientacao(risco, False), "acao": None,
                    "fontes": ["SAMU 192", "CVV 188"], "modo": "emergencia"}
        if not texto.strip() or len(texto) > 500 or bloquear(texto):
            raise FalhaFerramenta("entrada-bloqueada")
        if re.search(r"\b(?:nao|nem|talvez|ou|mas)\b", normalizar(texto)):
            raise Esclarecer("Esclareça um pedido administrativo por vez. Nenhuma alteração foi feita.")
        _prazo(contexto)
        fragmentos = partes(texto)
        plano = []
        for fragmento in fragmentos:
            d = decidir(fragmento, contexto.ferramentas())
            if d.codigo == "convencional":
                if len(fragmentos) > 1:
                    raise Esclarecer("Use os formulários para alterações e envie as consultas separadamente.")
                e.update(codigo="convencional", estado="orientada")
                return routing.orientar("convencional")
            nome, estrategia = d.nome, d.estrategia
            if not nome and d.candidatas and seletor is not None and not e["chamadas_modelo"]:
                # O harness injeta o seletor. A aplicação nunca fornece um.
                candidatas = tuple(n for n in d.candidatas if responsavel(n, contexto.perfil))
                dominios = {responsavel(n, contexto.perfil).nome for n in candidatas}
                if len(dominios) != 1:
                    raise FalhaFerramenta("resposta-invalida")
                e["chamadas_modelo"] += 1
                e["modelo_por_agente"][next(iter(dominios))] = 1
                nome, _ = seletor.selecionar(fragmento, candidatas, contexto.prazo)
                estrategia = "llm"
                if nome == "esclarecer":
                    nome = None
                elif nome not in candidatas:
                    raise FalhaFerramenta("resposta-invalida")
            if nome is None:
                raise Esclarecer("Esclareça qual informação administrativa deseja consultar. A recepção pode ajudar; a fila não é monitorada continuamente.")
            agente = responsavel(nome, contexto.perfil)
            plano.append((agente, Pedido(texto=fragmento, ferramenta=nome, estrategia=estrategia)))
        if len({a.nome for a, _ in plano}) != len(plano) or len({p.ferramenta for _, p in plano}) != len(plano):
            raise Esclarecer("Envie até dois pedidos de áreas distintas, sem repetir consultas.")
        e.update(estado="autorizada", candidatas=[p.ferramenta for _, p in plano],
                 colaboracao=len(plano) == 2)
        respostas = []
        agente_atual = [None]

        class Capacidade:
            def ler(self, nome, parametros, prazo):
                agente_atual[0].autorizar(nome, contexto.perfil)
                if prazo != contexto.prazo:
                    raise FalhaFerramenta("timeout")
                return leituras.ler(nome, parametros, prazo)

        def chamada(evento):
            if evento["resultado"] == "sucesso":
                e["ferramentas"].append(evento["nome"])

        executor = Executor(contexto.ferramentas(), Capacidade(), chamada, contexto.prazo)
        for agente, pedido in plano:
            _prazo(contexto)
            agente_atual[0] = agente
            execucao.estado = "executando"
            execucao.agente = execucao.dominio = agente.nome
            execucao.intencao = pedido.ferramenta
            execucao.ferramentas_autorizadas = tuple(n for n in agente.ferramentas if contexto.perfil in REGISTRO[n].perfis)
            e["agentes"].append(agente.nome)
            passo = {"agente": agente.nome, "ferramenta": pedido.ferramenta,
                     "estrategia": pedido.estrategia, "codigo": "falha"}
            iniciou_passo = time.monotonic()
            try:
                r = agente.executar(pedido, contexto, executor)
                passo["codigo"] = r.codigo
                execucao.parametros_validados = r.parametros
                execucao.resultados.append(r)
                respostas.append(routing.orientar("esclarecimento",
                    "Não encontrei essa informação na base institucional. Confirme com a recepção.")
                    if r.codigo == "sem-fonte" else montar([{"nome": r.ferramenta, "dados": r.dados}]))
                _prazo(contexto)
            except Limitacao as exc:
                passo["codigo"] = "limitacao"
                respostas.append(routing.orientar("esclarecimento", str(exc)))
            except Esclarecer as exc:
                passo["codigo"] = "esclarecimento"
                respostas.append(routing.orientar("esclarecimento", str(exc)))
            finally:
                passo["duracao_ms"] = (time.monotonic()-iniciou_passo)*1000
                e["etapas"].append(passo)
        codigos = [p["codigo"] for p in e["etapas"]]
        sucesso = all(c == "sucesso" for c in codigos)
        algum = "sucesso" in codigos
        e.update(codigo="sucesso" if sucesso else "parcial" if algum else
                 "limitacao" if all(c == "limitacao" for c in codigos) else "esclarecimento",
                 humano=not sucesso, concluida=sucesso, estado="concluida" if sucesso else "orientada")
        resposta = _consolidar(respostas)
        _prazo(contexto)
        return resposta
    except Esclarecer as exc:
        e.update(codigo="esclarecimento", humano=True, estado="orientada")
        return routing.orientar("esclarecimento", str(exc))
    except Exception as exc:
        codigo = exc.codigo if isinstance(exc, (FalhaFerramenta, FalhaProvedor)) else "backend-indisponivel"
        codigo = codigo if codigo in CODIGOS_FALHA else "backend-indisponivel"
        e.update(codigo="bloqueio" if codigo in ("sem-permissao", "entrada-bloqueada", "resultado-inseguro") else codigo,
                 bloqueio=codigo in ("sem-permissao", "entrada-bloqueada", "resultado-inseguro"),
                 fallback=True, humano=True, concluida=False, estado="interrompida")
        return dict(FALLBACK)
    finally:
        execucao.estado = e["estado"]
        e["duracao_ms"] = (time.monotonic()-inicio)*1000
        # Falha do registrador/auditoria deve propagar: nunca converter em sucesso.
        registrar(e)


def _prazo(contexto):
    if time.monotonic() >= contexto.prazo:
        raise FalhaFerramenta("timeout")


def _consolidar(respostas):
    r = {"resposta": "\n\n".join(p["resposta"] for p in respostas),
         "acao": next((p["acao"] for p in respostas if p["acao"]), None),
         "fontes": list(dict.fromkeys(f for p in respostas for f in p["fontes"])),
         "modo": "dados_pessoais" if any(p["modo"] == "dados_pessoais" for p in respostas) else "orientacao",
         "cartoes": [c for p in respostas for c in p.get("cartoes", [])][:20]}
    return RespostaAssistente.model_validate(r).model_dump(exclude_unset=True)
