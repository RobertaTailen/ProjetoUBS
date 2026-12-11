"""Sondagens de segurança/integridade em bancos descartáveis (TestClient) e no servidor local."""
import io
import json
import os
import sqlite3
import sys
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path

SP = Path(__file__).parent
sys.path.insert(0, os.getcwd())
import httpx
from fastapi.testclient import TestClient

from app import assistente, auth
from app.main import app, relogio

relog = {"t": datetime(2027, 1, 11, 8, 0)}
app.dependency_overrides[relogio] = lambda: relog["t"]
V = "/api/v1"


def novo_banco(nome, demo="1", auto="0", segredo=None, manter=False):
    p = SP / nome
    if not manter and p.exists():
        p.unlink()
    os.environ.update(AGENDAUBS_DB=str(p), AGENDAUBS_DEMO=demo, AGENDAUBS_AUTO_SEED=auto)
    os.environ.pop("AGENDAUBS_SECRET", None)
    if segredo:
        os.environ["AGENDAUBS_SECRET"] = segredo


def tok(c, u):
    r = c.post(V + "/auth/login", json={"login": u, "senha": u + "123"})
    return {"Authorization": "Bearer " + r.json()["token"]}


print("== S1 /demo/seed sem autenticação (banco vazio, AUTO_SEED=0)")
novo_banco("s1.db")
with TestClient(app) as c:
    r = c.post(V + "/demo/seed")
    print("status", r.status_code, {k: r.json().get(k) for k in ("pacientes", "profissionais")})
    print("login paciente/paciente123 criado pelo anônimo:", c.post(V + "/auth/login", json={"login": "paciente", "senha": "paciente123"}).status_code)

    print("== S2 tokens previsíveis do seed no link público")
    con = sqlite3.connect(os.environ["AGENDAUBS_DB"])
    print("tokens previsíveis:", con.execute("SELECT COUNT(*) FROM consultas WHERE token LIKE 'hoje-%' OR token LIKE 'hist-%'").fetchone()[0])
    alvo = con.execute("SELECT c.token FROM consultas c JOIN vagas v ON v.id=c.vaga_id WHERE c.token LIKE 'hoje-%' AND v.inicio > ?", (relog['t'].isoformat(),)).fetchone()[0]
    con.close()
    print("token:", alvo, "| GET sem login:", c.get(f"{V}/confirmacoes/{alvo}").json())
    r = c.post(f"{V}/confirmacoes/{alvo}", json={"acao": "cancelar"})
    print("POST cancelar sem login:", r.status_code, r.json().get("status"))

    print("== S3 segredo padrão permite forjar token de gerente")
    forjado, _ = auth.emitir_token("intruso-inexistente", "gerente")
    h = {"Authorization": "Bearer " + forjado}
    print("GET /auditoria:", c.get(V + "/auditoria", headers=h).status_code, "| GET /pacientes:", c.get(V + "/pacientes", headers=h).status_code)

    print("== S4 força bruta no login")
    codes = Counter(c.post(V + "/auth/login", json={"login": "gerente", "senha": f"errada{i}"}).status_code for i in range(25))
    print("25 tentativas erradas:", dict(codes), "| depois, senha certa:", c.post(V + "/auth/login", json={"login": "gerente", "senha": "gerente123"}).status_code)

    G = tok(c, "gerente")
    print("== S5 limit negativo")
    print("/pacientes?limit=-1 ->", len(c.get(V + "/pacientes?limit=-1", headers=G).json()),
          "| /auditoria?limit=-1 ->", len(c.get(V + "/auditoria?limit=-1", headers=G).json()), "registros (teto declarado 500)")
    print("== S6 X-Request-ID do cliente")
    grande = "A" * 5000 + " rid=falso"
    r = c.get("/", headers={"X-Request-ID": grande})
    print("tamanho refletido:", len(r.headers["X-Request-ID"]))
    print("== S7 cabeçalhos de segurança")
    print({k: r.headers.get(k) for k in ("content-security-policy", "x-frame-options", "x-content-type-options", "strict-transport-security", "referrer-policy")})
    print("== S8 validação de entrada")
    r = c.post(V + "/pacientes", headers=G, json={"cpf": "00000000000", "nome": "   ", "telefone": "0000000000"})
    print("nome só com espaços / CPF 000... ->", r.status_code)
    r = c.get(V + "/faltosos?inicio=2027-99-99&fim=abcd-00-00", headers=G)
    r2 = c.get(V + "/indicadores?inicio=2027-99-99&fim=2027-99-99", headers=G)
    print("datas impossíveis em /indicadores ->", r2.status_code)

print("== S9 contas demo persistem com AGENDAUBS_DEMO=0")
novo_banco("s9.db")
with TestClient(app):
    pass
novo_banco("s9.db", demo="0", segredo="x" * 64, manter=True)
with TestClient(app) as c:
    print("login gerente/gerente123 com DEMO=0:", c.post(V + "/auth/login", json={"login": "gerente", "senha": "gerente123"}).status_code)
novo_banco("s9b.db", demo="0")
try:
    with TestClient(app):
        print("subiu sem segredo")
except RuntimeError as e:
    print("DEMO=0 sem segredo ->", e)
novo_banco("s9c.db", demo="0", segredo="y" * 64)
with TestClient(app) as c:
    con = sqlite3.connect(os.environ["AGENDAUBS_DB"])
    print("DEMO=0 em banco novo: usuários =", con.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0], "(não há rota para criar usuário)")
    con.close()

print("== S10 oferta vencida continua reservando a vaga sem o job")
novo_banco("s10.db")
with TestClient(app) as c:
    G = tok(c, "gerente")
    prof = c.post(V + "/profissionais", headers=G, json={"nome": "Prof Teste", "tipo": "medico"}).json()["id"]
    c.post(V + "/agendas", headers=G, json={"profissional_id": prof, "data": "2027-01-14", "inicio": "08:00", "fim": "09:00"})
    vagas = c.get(V + "/vagas?data=2027-01-14", headers=G).json()
    pac = [c.post(V + "/pacientes", headers=G, json={"cns": f"70000000000000{i}", "nome": f"Pessoa {i}", "telefone": f"1199999000{i}"}).json()["id"] for i in range(1, 4)]
    cons = c.post(V + "/consultas", headers=G, json={"vaga_id": vagas[0]["id"], "paciente_id": pac[0]}).json()
    c.post(V + "/lista-espera", headers=G, json={"paciente_id": pac[1], "tipo_profissional": "medico"})
    of = c.post(f"{V}/consultas/{cons['id']}/cancelamento", headers=G).json()["oferta_lista_espera"]
    relog["t"] = datetime(2027, 1, 11, 20, 0)
    livres = [v["id"] for v in c.get(V + "/vagas?data=2027-01-14", headers=G).json()]
    r = c.post(V + "/consultas", headers=G, json={"vaga_id": vagas[0]["id"], "paciente_id": pac[2]})
    a = c.post(f"{V}/ofertas/{of['id']}/aceite", headers=G)
    print("10h depois (validade 2h): vaga listada livre?", vagas[0]["id"] in livres, "| agendar:", r.status_code, r.json().get("title"), "| aceite:", a.status_code)
    relog["t"] = datetime(2027, 1, 11, 8, 0)

    print("== S11 quem agenda direto continua na lista de espera")
    c.post(V + "/lista-espera", headers=G, json={"paciente_id": pac[2], "tipo_profissional": "medico"})
    c.post(V + "/consultas", headers=G, json={"vaga_id": vagas[1]["id"], "paciente_id": pac[2]})
    print("ainda na fila:", pac[2] in [x["paciente_id"] for x in c.get(V + "/lista-espera", headers=G).json()])
    print("== S12 equipe cancela consulta que já passou")
    cons = c.post(V + "/consultas", headers=G, json={"vaga_id": vagas[2]["id"], "paciente_id": pac[0]}).json()
    relog["t"] = datetime(2027, 1, 20, 8, 0)
    r = c.post(f"{V}/consultas/{cons['id']}/cancelamento", headers=G)
    print("cancelar consulta de 6 dias atrás:", r.status_code)
    relog["t"] = datetime(2027, 1, 11, 8, 0)

print("== S13 caminho LLM com resposta simulada (sem chamar o LM Studio)")
os.environ.update(AGENDAUBS_LLM="1", AGENDAUBS_LLM_MODEL="modelo-simulado")
enviado = {}


def falso(req, timeout):
    enviado["url"], enviado["corpo"] = req.full_url, json.loads(req.data)
    return io.BytesIO(json.dumps({"choices": [{"message": {"content": "texto reescrito"}}]}).encode())


original = assistente.urlopen
assistente.urlopen = falso
r = assistente.orientar("como agendar consulta")
print("modo", r["modo"], "| chaves", sorted(r), "| enviado ao modelo:", enviado["corpo"]["messages"][1]["content"][:60])


def quebrado(req, timeout):
    raise OSError("indisponível")


assistente.urlopen = quebrado
print("LLM indisponível -> modo", assistente.orientar("como agendar consulta")["modo"])
assistente.urlopen = original
os.environ.pop("AGENDAUBS_LLM")
app.dependency_overrides.clear()
