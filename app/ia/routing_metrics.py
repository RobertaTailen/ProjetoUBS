"""Agregados de roteamento sem texto, identidade, parâmetros ou resultados pessoais."""
import math
import threading
from collections import Counter, defaultdict, deque

ESTRATEGIAS = frozenset({"regras", "ml", "recuperacao", "llm", "humano", "seguranca"})


class MetricasRouter:
    def __init__(self):
        self.trava = threading.Lock()
        self.contagens = Counter()
        self.duracoes = defaultdict(lambda: deque(maxlen=2048))
        self.somas = Counter()
        self.ferramentas = Counter()

    def registrar(self, e):
        estrategia = e["estrategia"] if e["estrategia"] in ESTRATEGIAS else "humano"
        with self.trava:
            self.contagens[estrategia] += 1
            self.contagens["interacoes"] += 1
            self.contagens["chamadas_modelo"] += e["chamadas_modelo"]
            self.contagens["sem_chamada_modelo"] += not e["chamadas_modelo"]
            # Economia comprovável: renderização canônica após leitura concluída dispensa a segunda geração legada.
            self.contagens["geracoes_renderizacao_dispensadas"] += bool(e["ferramentas"])
            for k in ("fallback", "timeout", "bloqueio", "humano"):
                self.contagens[k+"_total"] += bool(e[k])
            self.contagens[e["origem"]] += 1
            self.duracoes[estrategia].append(e["duracao_ms"])
            self.somas[estrategia] += e["duracao_ms"]
            self.ferramentas.update(e["ferramentas"])

    def resumo(self):
        with self.trava:
            estrategias = {}
            for k in sorted(ESTRATEGIAS):
                valores = sorted(self.duracoes[k])
                n = self.contagens[k]
                estrategias[k] = {"quantidade": n, "media_ms": self.somas[k]/n if n else None,
                    "p95_ms": valores[math.ceil(.95*len(valores))-1] if valores else None,
                    "amostra_p95": len(valores)}
            return {"escopo": "processo-atual; P95 últimas 2048 por estratégia", "estrategias": estrategias,
                    "contagens": dict(self.contagens), "ferramentas": dict(self.ferramentas)}


metricas = MetricasRouter()
