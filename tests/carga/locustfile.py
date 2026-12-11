"""Teste de carga do RNF-PERF-01: P95 da listagem de vagas <= 500 ms com 50 usuários.

Uso (com a API rodando e os dados de demonstração carregados):
    locust -f tests/carga/locustfile.py --host http://localhost:8000 \
           --headless -u 50 -r 10 -t 60s --csv resultados/carga
"""
from datetime import date, timedelta

from locust import HttpUser, between, task


def proximo_dia_util() -> str:
    d = date.today() + timedelta(days=1)
    while d.weekday() >= 5:
        d += timedelta(days=1)
    return d.isoformat()


class Recepcao(HttpUser):
    wait_time = between(1, 3)  # uma recepcionista clica a cada 1 a 3 segundos

    def on_start(self):
        r = self.client.post("/api/v1/auth/login", json={"login": "recepcao", "senha": "recepcao123"})
        self.client.headers["Authorization"] = "Bearer " + r.json()["token"]
        self.dia = proximo_dia_util()

    @task(5)
    def vagas_livres(self):
        self.client.get(f"/api/v1/vagas?data={self.dia}", name="GET /vagas")

    @task(3)
    def consultas_do_dia(self):
        self.client.get(f"/api/v1/consultas?data={self.dia}", name="GET /consultas")

    @task(1)
    def tarefas(self):
        self.client.get("/api/v1/tarefas", name="GET /tarefas")
