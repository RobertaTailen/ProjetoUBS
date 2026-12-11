"""Concorrência e durabilidade contra o servidor local (banco de teste isolado)."""
import sqlite3
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

import httpx

V = "http://127.0.0.1:8000/api/v1"
DB = sys.argv[1]
c = httpx.Client(timeout=60)


def login(u):
    return {"Authorization": "Bearer " + c.post(V + "/auth/login", json={"login": u, "senha": u + "123"}).json()["token"]}


def paralelo(n, fn):
    def um(i):
        with httpx.Client(timeout=60) as x:
            try:
                return fn(x, i).status_code
            except Exception as e:
                return type(e).__name__
    with ThreadPoolExecutor(n) as ex:
        return Counter(ex.map(um, range(n)))


G = login("gerente")
prof = c.post(V + "/profissionais", headers=G, json={"nome": "Prof Concorrencia", "tipo": "medico"}).json()["id"]
dia = (datetime.now() + timedelta(days=90)).date().isoformat()
c.post(V + "/agendas", headers=G, json={"profissional_id": prof, "data": dia, "inicio": "08:00", "fim": "12:00"}).raise_for_status()
vagas = [v["id"] for v in c.get(V + f"/vagas?data={dia}", headers=G).json() if v["profissional_id"] == prof]
pacs = [x["id"] for x in c.get(V + "/pacientes?limit=40", headers=G).json()]

print("C1 20 agendamentos simultâneos na mesma vaga:", dict(paralelo(20, lambda x, i: x.post(V + "/consultas", headers=G, json={"vaga_id": vagas[0], "paciente_id": pacs[i]}))))
print("C2 20 repetições simultâneas com a mesma Idempotency-Key:", dict(paralelo(20, lambda x, i: x.post(V + "/consultas", headers={**G, "Idempotency-Key": "conc-1"}, json={"vaga_id": vagas[1], "paciente_id": pacs[0]}))))

cons = c.get(V + f"/consultas?data={dia}", headers=G).json()[0]
fila = c.post(V + "/lista-espera", headers=G, json={"paciente_id": pacs[25], "tipo_profissional": "medico", "prioridade": 1})
of = c.post(f"{V}/consultas/{cons['id']}/cancelamento", headers=G).json()["oferta_lista_espera"]
print("C3 20 aceites simultâneos da mesma oferta:", dict(paralelo(20, lambda x, i: x.post(f"{V}/ofertas/{of['id']}/aceite", headers=G))))

for n in (20, 60, 120):
    t = time.time()
    r = paralelo(n, lambda x, i: x.post(V + "/auth/login", json={"login": "gerente", "senha": "errada-de-proposito"}))
    print(f"C4 {n} logins errados simultâneos (sem autenticação): {dict(r)} em {time.time() - t:.1f}s")

print("C5 durabilidade: leitor mantém o banco ocupado por 8s enquanto se cadastra um paciente")
leitor = sqlite3.connect(DB, isolation_level=None)
leitor.execute("BEGIN")
leitor.execute("SELECT COUNT(*) FROM pacientes").fetchone()
t = time.time()
r = c.post(V + "/pacientes", headers=G, json={"cns": "755555555555501", "nome": "Ficticio Durabilidade", "telefone": "11955550001"})
print(f"   resposta ao cliente: {r.status_code} id={r.json().get('id')} em {time.time() - t:.2f}s")
time.sleep(8)
leitor.execute("COMMIT")
time.sleep(1)
n = leitor.execute("SELECT COUNT(*) FROM pacientes WHERE cns='755555555555501'").fetchone()[0]
print(f"   registros persistidos após liberar o banco: {n}")
leitor.close()
