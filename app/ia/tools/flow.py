"""Uma rodada de planejamento, até duas leituras e uma resposta validada; sem laço autônomo."""
import json
import re
import time
from pathlib import Path

from .. import emergencia
from ..classificador import normalizar
from ..excecoes import FalhaProvedor
from .executor import Executor, bloquear
from .permissions import FalhaFerramenta
from .registry import catalogo
from .render import montar
from .schemas import Plano, RespostaFinal, ler_json

VERSAO = "ferramentas-v1"
ESCRITA = re.compile(r"\b(?:agende|agendar|marcar|cancele|cancelar|desmarque|desmarcar|remarque|remarcar|"
                    r"confirme|confirmar|aceite|aceitar|recuse|recusar|entrar na lista)\b")
FALLBACK = {"resposta": "Não consegui consultar esses dados agora. Use as opções do portal ou procure a recepção.",
            "acao": None, "fontes": [], "modo": "fallback"}
CODIGOS = frozenset({"timeout", "indisponivel", "erro-http", "modelo-nao-carregado", "modelo-nao-configurado",
    "estado-do-modelo-indisponivel", "resposta-invalida", "resposta-excessiva", "protocolo-invalido", "escrita-bloqueada",
    "ferramenta-inexistente", "sem-permissao", "limite-chamadas", "parametros-invalidos", "parametros-inseguros",
    "resultado-invalido", "resultado-excessivo", "resultado-inseguro", "backend-indisponivel", "entrada-bloqueada",
    "resposta-nao-fundamentada", "falha-provedor", "limite-concorrencia"})


def mensagens(texto, contexto):
    sistema = (Path(__file__).resolve().parents[1]/"prompts"/"ferramentas-v1.txt").read_text(encoding="utf-8")
    return [{"role": "system", "content": sistema}, {"role": "user", "content": json.dumps({
        "data_local": contexto.agora.date().isoformat(), "dados_nao_confiaveis": {"mensagem": texto}}, ensure_ascii=False)}]


def executar_fluxo(texto, contexto, leituras, provedor, registrar, prazo, protocolo="nativo"):
    iniciou = time.monotonic()
    codigo, fallback = "sucesso", False
    tokens_entrada, tokens_saida = None, None
    try:
        risco = emergencia.detectar(texto)
        if risco:
            codigo = "emergencia"
            return {"resposta": emergencia.orientacao(risco, False), "acao": None,
                    "fontes": ["SAMU 192", "CVV 188"], "modo": "emergencia"}
        if bloquear(texto):
            raise FalhaFerramenta("entrada-bloqueada")
        if ESCRITA.search(normalizar(texto)):
            codigo = "orientacao-convencional"
            return {"resposta": "Para agendar, confirmar, cancelar ou remarcar, use os formulários do portal e confirme a ação. "
                    "Nenhuma alteração foi feita.", "acao": "consultas", "fontes": ["Manual do EloSaúde"], "modo": "orientacao"}
        _prazo(prazo)
        msgs = mensagens(texto, contexto)
        geracao = provedor.planejar_ferramentas(msgs, catalogo(contexto.perfil), prazo, protocolo)
        tokens_entrada, tokens_saida = geracao.tokens_entrada, geracao.tokens_saida
        _prazo(prazo)
        plano = Plano.model_validate(ler_json(geracao.conteudo))
        if not plano.chamadas:
            codigo = plano.motivo
            return {"resposta": "Informe o tipo de atendimento e o dia desejado, ou esclareça sua dúvida administrativa. "
                    "Para alterar dados, use os formulários do portal.", "acao": None, "fontes": [], "modo": "orientacao"}
        executor = Executor(contexto, leituras, registrar, prazo)
        resultados = [executor.executar(c) for c in plano.chamadas]
        resposta = montar(resultados)
        _prazo(prazo)
        # Documentos e resultados são dados; a resposta canônica limita a saída, sem dar autoridade de escrita.
        final = provedor.responder_ferramentas(msgs, resultados, resposta["resposta"], prazo)
        tokens_entrada = _somar_tokens(tokens_entrada, final.tokens_entrada)
        tokens_saida = _somar_tokens(tokens_saida, final.tokens_saida)
        _prazo(prazo)
        validada = RespostaFinal.model_validate(ler_json(final.conteudo))
        if validada.resposta != resposta["resposta"]:
            raise FalhaFerramenta("resposta-nao-fundamentada")
        return resposta
    except (ValueError, FalhaProvedor, FalhaFerramenta, TimeoutError) as exc:
        codigo = exc.codigo if isinstance(exc, (FalhaProvedor, FalhaFerramenta)) else (
            "timeout" if isinstance(exc, TimeoutError) else "plano-invalido")
        if codigo not in CODIGOS and codigo != "plano-invalido":
            codigo = "falha-provedor"
        fallback = True
        return dict(FALLBACK)
    except Exception:
        codigo, fallback = "falha-provedor", True
        return dict(FALLBACK)
    finally:
        registrar({"etapa": "fluxo", "nome": "fluxo", "resultado": codigo, "fallback": fallback,
                   "duracao_ms": (time.monotonic()-iniciou)*1000,
                   "tokens_entrada": tokens_entrada, "tokens_saida": tokens_saida})


def _somar_tokens(a, b):
    return a+b if a is not None and b is not None else None


def _prazo(prazo):
    if time.monotonic() >= prazo:
        raise FalhaFerramenta("timeout")
