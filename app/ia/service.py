"""AI Core administrativo. Interpretação nunca é convertida em escrita ou ferramenta."""
import os
import threading
import time
from dataclasses import dataclass

from pydantic import ValidationError

from . import emergencia
from .config import ConfigIA, carregar_config
from .contratos import InterpretacaoLLM, validar_saida
from .excecoes import FalhaProvedor
from .guardrails import fontes_seguras, saida_fundamentada, verificar_entrada
from .prompting import TEXTOS, catalogo, construir
from .provedor import criar_provedor
from .providers.fallback import responder
from .telemetria import EventoIA, metricas

_VAGAS = threading.BoundedSemaphore(2)


@dataclass(frozen=True)
class ResultadoIA:
    resposta: dict
    evento: EventoIA | None = None
    interpretacao: InterpretacaoLLM | None = None


def perfil_da_mensagem(texto: str, leitura: dict, fontes: list[dict]) -> str:
    if any(t in texto.lower() for t in ("recepcionista", "uma pessoa", "atendimento humano")):
        return "humano"
    if fontes:
        return "institucional"
    if any(t in texto.lower() for t in ("agendar", "marcar uma", "reservar um")):
        return "agendamento"
    if leitura["intencao"] == "incerta":
        return "esclarecimento"
    return {"remarcar": "remarcacao", "confirmar": "administrativo", "cancelar": "administrativo"}.get(
        leitura["intencao"], "intencoes")


def interpretar(texto: str, tradicional: dict, leitura: dict, *, config=None, provedor=None) -> ResultadoIA:
    """Usado no assistente e na avaliação; config e provedor podem ser injetados por testes."""
    inicio = time.monotonic()
    fontes = ([{"id": "faq-1", "texto": tradicional["resposta"], "fonte": tradicional["fontes"][0]}]
              if tradicional.get("modo") == "recuperacao" and tradicional.get("fontes") else [])
    if not fontes_seguras(fontes):
        evento = EventoIA("tradicional", "intencao-v2", "", 0, "outro", "documento-inseguro", True, True, True, False)
        metricas.registrar(evento)
        return ResultadoIA({"resposta": TEXTOS["recepcao"], "acao": None,
                            "fontes": [], "modo": "fallback"}, evento)
    try:
        config = config or carregar_config()
    except (ValueError, ValidationError):
        evento = EventoIA("nenhum", "", "", 0, "outro", "configuracao-invalida", True, True, True, False)
        metricas.registrar(evento)
        return ResultadoIA(responder(tradicional), evento)
    if not config.habilitada:
        return ResultadoIA(responder(tradicional))
    perfil = perfil_da_mensagem(texto, leitura, fontes)
    versao = catalogo()[perfil]["versao"]
    bloqueio = verificar_entrada(texto)
    risco = emergencia.detectar(texto)
    if risco:
        bloqueio = "emergencia"
    if os.getenv("AGENDAUBS_DEMO", "0") != "1":
        bloqueio = "somente-dados-sinteticos"
    p = provedor or criar_provedor(config)
    saida, geracao, falha = None, None, bloqueio
    ocupou = False
    try:
        if bloqueio:
            raise FalhaProvedor(bloqueio)
        ocupou = _VAGAS.acquire(blocking=False)
        if not ocupou:
            raise FalhaProvedor("limite-concorrencia")
        geracao = p.gerar(construir(texto, perfil, fontes), InterpretacaoLLM.model_json_schema())
        saida = validar_saida(geracao.conteudo)
        if not saida_fundamentada(saida, texto, fontes):
            bloqueio = "resposta-nao-fundamentada"
            raise FalhaProvedor(bloqueio)
        # Divergência de intenções conhecidas não escolhe uma operação: a orientação original prevalece.
        if leitura["intencao"] in ("confirmar", "cancelar", "remarcar") and saida.intent != leitura["intencao"]:
            bloqueio = "divergencia"
            raise FalhaProvedor(bloqueio)
    except FalhaProvedor as exc:
        falha = exc.codigo
    except (ValueError, ValidationError, TypeError):
        falha = "saida-invalida"
        bloqueio = falha
    except Exception:
        # Não registrar a exceção: ela pode conter corpo, texto ou credencial do servidor.
        falha = "falha-provedor"
    finally:
        if ocupou:
            _VAGAS.release()
    resposta = responder(tradicional)
    if not falha and config.modo == "assistido":
        resposta = {"resposta": saida.response, "acao": {"consultas": "consultas", "agendar": "agendar",
                    "espera": "espera"}.get(saida.suggested_action),
                    "fontes": tradicional.get("fontes", []) if saida.source_ids else ["Manual do EloSaúde"],
                    "modo": "orientacao"}
    if risco:
        resposta = {"resposta": emergencia.orientacao(risco, False), "acao": None,
                    "fontes": ["SAMU 192", "CVV 188"], "modo": "emergencia"}
    evento = EventoIA(p.nome, p.modelo, "sistema-v1/" + versao,
                      round((time.monotonic() - inicio) * 1000, 2), saida.intent if saida else "outro",
                      falha or ("sombra" if config.modo == "sombra" else "validada"), bool(falha), bool(bloqueio),
                      resposta.get("modo") in ("fallback", "seguranca", "emergencia") or
                      bool(not falha and config.modo == "assistido" and saida and saida.requires_human), p.nome == "simulado",
                      geracao.tokens_entrada if geracao else None, geracao.tokens_saida if geracao else None)
    metricas.registrar(evento)
    return ResultadoIA(resposta, evento, saida)


def status() -> dict:
    try:
        c = carregar_config()
    except (ValueError, ValidationError):
        return {"habilitada": False, "provedor": "nenhum", "modelo": "", "modo": "sombra",
                "disponivel": False, "motivo": "configuracao-invalida", "simulado": False,
                "prompts": {k: v["versao"] for k, v in catalogo().items()}}
    p = criar_provedor(c)
    estado = p.disponibilidade() if c.habilitada else None
    return {"habilitada": c.habilitada, "provedor": p.nome, "modelo": p.modelo, "modo": c.modo,
            "disponivel": estado.disponivel if estado else False,
            "motivo": estado.motivo if estado else "desligada", "simulado": p.nome == "simulado",
            "prompts": {"sistema": "sistema-v1", **{k: v["versao"] for k, v in catalogo().items()}}}


def registrar_bloqueio(codigo: str) -> EventoIA:
    """Eventos pré-modelo também são visíveis com a geração desligada."""
    evento = EventoIA("tradicional", "intencao-v2", "", 0, "outro", codigo, False, True, True, False)
    metricas.registrar(evento)
    return evento
