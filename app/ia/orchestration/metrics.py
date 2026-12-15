"""Métricas técnicas sem conteúdo ou identidade; amostra delimitada por agente/origem."""
import math
import threading
from collections import Counter, defaultdict, deque
from copy import deepcopy

from ..agents.registry import REGISTRO_AGENTES

ORIGENS = frozenset({"uso_local", "avaliacao_deterministica", "avaliacao_real", "simulacao"})


class MetricasAgentes:
    def __init__(self):
        self.trava = threading.Lock()
        self.contagens = Counter()
        self.agentes = defaultdict(Counter)
        self.duracoes = defaultdict(lambda: deque(maxlen=2048))
        self.somas = Counter()
        self.ultimo_fluxo = []

    def registrar(self, evento):
        origem = evento["origem"] if evento["origem"] in ORIGENS else "simulacao"
        with self.trava:
            self.contagens["interacoes"] += 1
            self.contagens[origem] += 1
            self.contagens["chamadas_modelo"] += evento["chamadas_modelo"]
            for k in ("fallback", "bloqueio", "humano", "colaboracao", "concluida"):
                self.contagens[k] += bool(evento[k])
            for nome, quantidade in evento.get("modelo_por_agente", {}).items():
                if nome in REGISTRO_AGENTES:
                    self.agentes[(origem, nome)]["chamadas_modelo"] += quantidade
            fluxo = []
            for p in evento["etapas"]:
                if p["agente"] not in REGISTRO_AGENTES:
                    continue
                chave = (origem, p["agente"])
                c = self.agentes[chave]
                c["solicitacoes"] += 1
                c["sucessos"] += p["codigo"] == "sucesso"
                c["falhas"] += p["codigo"] not in ("sucesso", "sem-fonte", "esclarecimento", "limitacao")
                c["fallback"] += bool(evento["fallback"])
                c["humano"] += p["codigo"] != "sucesso"
                c["bloqueios"] += bool(evento["bloqueio"])
                c["colaboracoes"] += bool(evento["colaboracao"])
                c[p["estrategia"]] += 1
                self.duracoes[chave].append(p["duracao_ms"])
                self.somas[chave] += p["duracao_ms"]
                # Não armazenar outros campos do evento ou resultados/argumentos.
                fluxo.append({k: p[k] for k in ("agente", "ferramenta", "estrategia", "codigo")})
            self.ultimo_fluxo = fluxo

    def resumo(self):
        with self.trava:
            agentes = {}
            for origem in sorted(ORIGENS):
                agentes[origem] = {}
                for nome in REGISTRO_AGENTES:
                    chave = (origem, nome)
                    c = self.agentes[chave]
                    tempos = sorted(self.duracoes[chave])
                    n = c["solicitacoes"]
                    agentes[origem][nome] = {"contagens": dict(c), "quantidade": n,
                        "media_ms": self.somas[chave]/n if n else None,
                        "p95_ms": tempos[math.ceil(.95*len(tempos))-1] if tempos else None,
                        "amostra_p95": len(tempos)}
            return {"escopo": "processo-atual; P95 últimas 2048 por agente e origem; exclui respostas anteriores ao orquestrador",
                    "contagens": dict(self.contagens), "agentes": agentes,
                    "ultimo_fluxo_tecnico": deepcopy(self.ultimo_fluxo)}


metricas = MetricasAgentes()
