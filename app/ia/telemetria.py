"""Agregados por processo, sem texto, prompt, credenciais ou identificador de paciente."""
import logging
import math
import threading
from collections import Counter, deque
from dataclasses import asdict, dataclass
from datetime import datetime, timezone

log = logging.getLogger("agendaubs.ia")


@dataclass(frozen=True)
class EventoIA:
    provedor: str
    modelo: str
    prompt: str
    duracao_ms: float
    intencao: str
    resultado: str
    fallback: bool
    bloqueio: bool
    humano: bool
    simulado: bool
    tokens_entrada: int | None = None
    tokens_saida: int | None = None


class Telemetria:
    def __init__(self):
        self._trava = threading.Lock()
        self._eventos = deque(maxlen=2048)
        self._contagem = Counter()
        self._duracao = 0.0
        self.inicio = datetime.now(timezone.utc).isoformat()

    def registrar(self, evento: EventoIA):
        with self._trava:
            self._eventos.append(evento)
            erros = {"timeout", "erro-http", "indisponivel", "resposta-excessiva", "resposta-invalida",
                     "saida-invalida", "resposta-nao-fundamentada", "falha-provedor", "estado-do-modelo-indisponivel",
                     "modelo-nao-carregado", "modelo-nao-configurado", "limite-concorrencia", "configuracao-invalida"}
            self._contagem.update(solicitacoes=1, falhas=int(evento.resultado in erros),
                                  fallbacks=int(evento.fallback), bloqueios=int(evento.bloqueio),
                                  encaminhamentos=int(evento.humano), simuladas=int(evento.simulado),
                                  timeouts=int(evento.resultado == "timeout"),
                                  tokens_entrada=evento.tokens_entrada or 0,
                                  tokens_saida=evento.tokens_saida or 0)
            self._duracao += evento.duracao_ms
        log.info("evento_ia %s", asdict(evento))

    def resumo(self):
        with self._trava:
            c = dict(self._contagem)
            latencias = sorted(e.duracao_ms for e in self._eventos)
            n = c.get("solicitacoes", 0)
            return {"desde": self.inicio, "escopo": "processo-atual", "solicitacoes": n,
                    **{k: c.get(k, 0) for k in ("falhas", "fallbacks", "bloqueios", "encaminhamentos",
                                               "simuladas", "timeouts", "tokens_entrada", "tokens_saida")},
                    "tempo_medio_ms": round(self._duracao / n, 2) if n else None,
                    "latencia_p95_ms": round(latencias[math.ceil(.95 * len(latencias)) - 1], 2) if latencias else None,
                    "amostra_p95": len(latencias)}


metricas = Telemetria()
