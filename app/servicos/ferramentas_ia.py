"""Ponte de autorização/persistência. O modelo só vê contratos e resultados mínimos sintéticos."""
import json
import sqlite3
import threading
import time
from datetime import date, timedelta
from pathlib import Path

from .. import db
from ..auth import modo_demo
from ..comum import auditar
from ..ia import assistente
from ..ia import routing, routing_config, routing_metrics
from ..ia.agents.registry import REGISTRO_AGENTES
from ..ia.orchestration import config as agentes_config, metrics as agentes_metrics, orchestrator
from ..ia.orchestration.context import ContextoExecucao
from ..ia.orchestration.policies import partes as partes_agentes
from ..ia.config import carregar_config
from ..ia.providers.ferramentas import SimuladoFerramentas
from ..ia.tools import config, flow, telemetry
from ..ia.tools.permissions import Contexto, FalhaFerramenta, autorizar
from ..ia.tools.registry import ESCRITAS_BLOQUEADAS, REGISTRO
from . import acesso, agendamento, gestao, lista_espera, mcp_local

_VAGAS = threading.BoundedSemaphore(2)
_VAGAS_ROUTER = threading.BoundedSemaphore(1)
RELATORIO = Path(__file__).resolve().parents[2]/"ml"/"relatorio_ferramentas.json"
RELATORIO_AGENTES = Path(__file__).resolve().parents[2]/"ml"/"relatorio_agentes.json"


class LeiturasControladas:
    def __init__(self, usuario, agora):
        self.usuario, self.agora = usuario, agora

    def ler(self, nome, entrada, prazo):
        autorizar(nome, self.usuario.perfil)  # repetir mesmo que o executor tenha autorizado
        restante = prazo-time.monotonic()
        if restante <= 0:
            raise FalhaFerramenta("timeout")
        uri = Path(db.caminho_banco()).resolve().as_uri()+"?mode=ro"
        con = sqlite3.connect(uri, uri=True, timeout=min(restante, 1))
        con.row_factory = sqlite3.Row
        try:
            con.execute("PRAGMA query_only=ON")
            con.set_progress_handler(lambda: int(time.monotonic() >= prazo), 100)
            return self._consultar(con, nome, entrada)
        except sqlite3.Error as exc:
            raise FalhaFerramenta("timeout" if time.monotonic() >= prazo else "backend-indisponivel") from exc
        finally:
            con.close()

    def _consultar(self, con, nome, p):
        if nome == "consultar_vagas":
            itens, dia = [], date.fromisoformat(p.inicio)
            while dia <= date.fromisoformat(p.fim) and len(itens) <= p.limite:
                itens += agendamento.listar_vagas(con, dia.isoformat(), p.tipo_profissional, True, self.agora,
                    expirar=False, limite=p.limite+1-len(itens), turno=p.turno)
                dia += timedelta(days=1)
            itens = [{"inicio": i["inicio"], "fim": i["fim"], "tipo_profissional": i["tipo"]} for i in itens]
        elif nome == "consultar_indicadores":
            d = gestao.indicadores(con, p.inicio, p.fim)
            return {"inicio": p.inicio, "fim": p.fim, **{k: d[k] for k in ("consultas", "presencas", "faltas", "absenteismo_pct")}}
        elif nome == "buscar_conhecimento":
            r = assistente.orientar(p.pergunta)
            trechos = [{"id": f"faq-{i+1}", "texto": d["resposta"], "fonte": d["fonte"]}
                       for i, d in enumerate(assistente.base()[0])
                       if r["modo"] == "recuperacao" and r["resposta"] == d["resposta"]][:1]
            return {"trechos": trechos}
        elif nome == "consultar_agenda_profissional":
            ident = acesso.vinculo(con, self.usuario.login, "profissional_id")
            itens = agendamento.agenda_do_profissional(con, ident, p.dia, self.agora, limite=p.limite+1)
            itens = [{k: i[k] for k in ("inicio", "tipo_profissional", "status")} for i in itens]
        else:
            pid = acesso.vinculo(con, self.usuario.login, "paciente_id")
            if nome == "consultar_meus_agendamentos":
                itens = agendamento.consultas_do_paciente(con, pid, self.agora, limite=p.limite+1,
                                                         somente_futuras=p.situacao == "futuras")
                itens = [{k: i[k] for k in ("inicio", "tipo_profissional", "status")} for i in itens]
            elif nome == "consultar_lista_espera":
                itens = lista_espera.lista_do_paciente(con, pid, self.agora, limite=p.limite+1)
                itens = [{"tipo_profissional": i["tipo_profissional"], "status": "OFERTADO" if i["oferta_id"]
                          else "AGUARDANDO"} for i in itens]
            else:  # único outro nome autorizado no registro para paciente
                itens = lista_espera.ofertas_disponiveis_do_paciente(con, pid, self.agora, p.limite+1)
        return {"itens": itens[:p.limite], "mais_resultados": len(itens) > p.limite}


def criar_provedor():
    # Gate B/C pendentes: não há fábrica que ative LM Studio para ferramentas nesta entrega.
    return SimuladoFerramentas()


def tentar(con, texto, usuario, agora):
    if agentes_habilitados():
        return _tentar_agentes(con, texto, usuario, agora)
    if router_habilitado():
        return _tentar_router(con, texto, usuario, agora)
    iniciou = time.monotonic()
    try:
        c, ia = config.carregar(), carregar_config()
        motivo = config.motivo_bloqueio(c, ia, modo_demo())
    except ValueError:
        return None
    if motivo:
        return None
    eventos = []
    def registrar(e):
        metadados = {**e, "simulado": True, "provedor": "simulado", "modelo": "roteiro-ferramentas-v1",
                     "modo": "avaliacao-simulada", "prompt": flow.VERSAO, "protocolo": "roteiro-simulado"}
        telemetry.metricas.registrar(metadados)
        eventos.append(metadados)
    if not _VAGAS.acquire(blocking=False):
        registrar({"etapa": "fluxo", "nome": "fluxo", "resultado": "limite-concorrencia", "fallback": True,
                   "duracao_ms": (time.monotonic()-iniciou)*1000})
        _auditar(con, agora, usuario.ator, eventos)
        return dict(flow.FALLBACK)
    try:
        try:
            provedor = criar_provedor()
        except Exception:
            registrar({"etapa": "fluxo", "nome": "fluxo", "resultado": "falha-provedor", "fallback": True,
                       "duracao_ms": (time.monotonic()-iniciou)*1000})
            _auditar(con, agora, usuario.ator, eventos)
            return dict(flow.FALLBACK)
        r = flow.executar_fluxo(texto, Contexto(usuario.perfil, agora), LeiturasControladas(usuario, agora),
            provedor, registrar, iniciou+c.timeout_s, c.protocolo)
        # Nenhuma transação de escrita é mantida durante as chamadas ao provedor.
        _auditar(con, agora, usuario.ator, eventos)
        return r
    finally:
        _VAGAS.release()


def _auditar(con, agora, ator, eventos):
    for e in eventos:
        auditar(con, agora, ator, "AI_FERRAMENTA", "ia", None, json.dumps(e, ensure_ascii=False))


def painel():
    try:
        c, ia = config.carregar(), carregar_config()
        motivo = config.motivo_bloqueio(c, ia, modo_demo())
        modelo = "roteiro-ferramentas-v1" if ia.provedor == "simulado" else ia.modelo
        protocolo = c.protocolo
    except ValueError:
        motivo, modelo, protocolo = "configuracao-invalida", "", "nao-configurado"
    try:
        avaliacao = json.loads(RELATORIO.read_text(encoding="utf-8"))
        if not isinstance(avaliacao, dict):
            raise ValueError("Relatório inválido")
    except (OSError, ValueError):
        avaliacao = None
    return {"habilitadas": motivo is None, "motivo": motivo or "avaliacao-simulada",
            "modo": "avaliacao-simulada" if motivo is None else "restrito", "modelo": modelo,
            "protocolo": protocolo, "gate_b": "pendente", "gate_c": "pendente", "prompt": flow.VERSAO,
            "mecanismo": "roteiro-simulado" if motivo is None else "nenhum",
            "registro": [f.contrato() for f in REGISTRO.values()],
            "escritas_bloqueadas": sorted(ESCRITAS_BLOQUEADAS), "metricas": telemetry.metricas.resumo(),
            "avaliacao": avaliacao,
            "roteamento": {"habilitado": router_habilitado(), "generativo": False,
                "modo": "desenvolvimento-local-sintetico", "versao": routing.VERSAO,
                "metricas": routing_metrics.metricas.resumo()},
            "agentes": {"habilitado": agentes_habilitados(), "generativo": False,
                "modo": "experimental-local-sintetico", "versao": orchestrator.VERSAO,
                "registro": [a.contrato() for a in REGISTRO_AGENTES.values()],
                "metricas": agentes_metrics.metricas.resumo(), "avaliacao": avaliacao_agentes()},
            "mcp": mcp_local.painel()}


def avaliacao_agentes():
    try:
        relatorio = json.loads(RELATORIO_AGENTES.read_text(encoding="utf-8"))
        resultado = relatorio["orquestrado"]
        if not isinstance(resultado, dict):
            return None
        return {k: resultado.get(k) for k in ("amostra", "conclusao_correta", "selecao_agentes",
            "selecao_ferramentas", "fundamentacao_estrutural", "latencia", "chamadas_modelo")}
    except (OSError, ValueError, KeyError, TypeError):
        return None


def agentes_habilitados():
    try:
        return agentes_config.carregar().habilitado and modo_demo()
    except ValueError:
        return False


def pedido_composto(texto):
    try:
        return len(partes_agentes(texto)) > 1
    except ValueError:
        # Excesso de partes também precisa chegar à recusa do orquestrador.
        return True


def _tentar_agentes(con, texto, usuario, agora):
    inicio = time.monotonic()
    eventos = []
    if not _VAGAS_ROUTER.acquire(blocking=False):
        eventos.append({"versao": orchestrator.VERSAO, "origem": "uso_local",
            "codigo": "limite-concorrencia", "agentes": [], "candidatas": [], "ferramentas": [],
            "etapas": [], "chamadas_modelo": 0, "fallback": True, "bloqueio": False,
            "humano": True, "colaboracao": False, "concluida": False, "estado": "interrompida",
            "duracao_ms": (time.monotonic()-inicio)*1000})
        resposta = dict(flow.FALLBACK)
    else:
        try:
            contexto = ContextoExecucao(usuario.login, usuario.perfil, agora,
                inicio+agentes_config.carregar().timeout_s)
            resposta = orchestrator.executar(texto, contexto, LeiturasControladas(usuario, agora), eventos.append)
        finally:
            _VAGAS_ROUTER.release()
    for evento in eventos:
        auditar(con, agora, usuario.ator, "AI_AGENTES", "ia", None, json.dumps(evento, ensure_ascii=False))
        agentes_metrics.metricas.registrar(evento)
    return resposta


def router_habilitado():
    try:
        return routing_config.carregar().habilitado and modo_demo()
    except ValueError:
        return False


def _tentar_router(con, texto, usuario, agora):
    iniciou = time.monotonic()
    eventos = []
    def registrar(e):
        routing_metrics.metricas.registrar(e)
        eventos.append(e)
    if not _VAGAS_ROUTER.acquire(blocking=False):
        registrar({"estrategia": "humano", "codigo": "limite-concorrencia", "chamadas_modelo": 0,
            "ferramentas": [], "fallback": True, "timeout": False, "bloqueio": False, "humano": True,
            "origem": "uso_local", "duracao_ms": (time.monotonic()-iniciou)*1000})
        resposta = dict(flow.FALLBACK)
    else:
        try:
            resposta = routing.executar(texto, Contexto(usuario.perfil, agora), LeiturasControladas(usuario, agora),
                registrar, iniciou+routing_config.carregar().timeout_s, estrategia="deterministica")
        finally:
            _VAGAS_ROUTER.release()
    for e in eventos:
        auditar(con, agora, usuario.ator, "AI_ROUTER", "ia", None, json.dumps(e, ensure_ascii=False))
    return resposta
