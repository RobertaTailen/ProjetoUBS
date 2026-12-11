"""Somente metadados com cardinalidade limitada; sem parâmetros ou resultados pessoais."""
import math
import threading
from collections import Counter, deque
from datetime import datetime, timezone


class TelemetriaFerramentas:
    def __init__(self):
        self.trava = threading.Lock()
        self.contagens = Counter()
        self.por_ferramenta = Counter()
        self.latencias = deque(maxlen=2048)
        self.duracao = 0.0
        self.desde = datetime.now(timezone.utc).isoformat()

    def registrar(self, e):
        chamada = e["etapa"] == "chamada"
        sucesso = e["resultado"] == "sucesso"
        with self.trava:
            self.contagens.update(interacoes=int(not chamada), chamadas=int(chamada),
                aprovadas=int(chamada and sucesso), bloqueadas=int(chamada and e["resultado"] in (
                    "sem-permissao", "escrita-bloqueada", "ferramenta-inexistente", "limite-chamadas", "parametros-inseguros")),
                erros_parametros=int(chamada and e["resultado"] == "parametros-invalidos"),
                falhas=int(chamada and not sucesso),
                acessos_negados=int(chamada and e["resultado"] == "sem-permissao"),
                fallbacks=int(e.get("fallback", False)),
                simuladas=int(chamada and e["simulado"]),
                reais=int(chamada and not e["simulado"]))
            if chamada:
                self.por_ferramenta[e["nome"]] += 1
                self.latencias.append(e["duracao_ms"])
                self.duracao += e["duracao_ms"]

    def resumo(self):
        with self.trava:
            n = self.contagens["chamadas"]
            l = sorted(self.latencias)
            return {"desde": self.desde, "escopo": "processo-atual", **{k: self.contagens[k] for k in (
                "interacoes", "chamadas", "aprovadas", "bloqueadas", "erros_parametros", "falhas", "acessos_negados",
                "fallbacks", "simuladas", "reais")}, "mais_utilizadas": dict(self.por_ferramenta.most_common()),
                "tempo_medio_ms": round(self.duracao/n, 2) if n else None,
                "latencia_p95_ms": round(l[math.ceil(.95*len(l))-1], 2) if l else None,
                "amostra_p95": len(l)}


metricas = TelemetriaFerramentas()
