"""Validação funcional por HTTP contra o servidor local (banco de teste isolado)."""
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import httpx

BASE = "http://127.0.0.1:8000"
V = "/api/v1"
c = httpx.Client(base_url=BASE, timeout=30)
resultados = []


def ok(area, nome, cond, obs=""):
    resultados.append((area, nome, bool(cond)))
    print(f"[{'OK ' if cond else 'FALHA'}] {area} | {nome} | {obs}")


for _ in range(60):
    try:
        c.get("/openapi.json").raise_for_status()
        break
    except Exception:
        time.sleep(0.5)

# ---------------- infraestrutura
for caminho in ("/", "/docs", "/redoc", "/openapi.json", "/static/index.html", "/static/portal.html",
                "/static/elosaude.svg", "/fhir/metadata"):
    r = c.get(caminho)
    ok("infra", f"GET {caminho}", r.status_code == 200, f"{r.status_code} {r.headers.get('content-type')} {len(r.content)}B")
spec = c.get("/openapi.json").json()
ops = [(m.upper(), p) for p, v in spec["paths"].items() for m in v]
ok("infra", "OpenAPI", spec["openapi"].startswith("3.1"), f"openapi={spec['openapi']} caminhos={len(spec['paths'])} operacoes={len(ops)}")
for m, p in ops:
    print("   ENDPOINT", m, p)
print("   securitySchemes:", spec.get("components", {}).get("securitySchemes"))
h = c.get("/").headers
print("   headers /:", dict(h))


# ---------------- autenticação
def login(u, s=None):
    return c.post(V + "/auth/login", json={"login": u, "senha": s or u + "123"})


T = {}
for u in ("gerente", "recepcao", "acs", "integracao", "paciente", "paciente2", "profissional"):
    r = login(u)
    ok("auth", f"login {u}", r.status_code == 200, r.status_code)
    T[u] = {"Authorization": "Bearer " + r.json()["token"]}
ok("auth", "senha errada -> 401", login("gerente", "errada").status_code == 401)
ok("auth", "sem token -> 401", c.get(V + "/pacientes").status_code == 401)


def g(u, path, **kw):
    return c.get(V + path, headers=T[u], **kw)


def p(u, path, body=None, headers=None):
    return c.post(V + path, headers={**T[u], **(headers or {})}, json=body)


agora = datetime.now(ZoneInfo("America/Sao_Paulo")).replace(tzinfo=None, microsecond=0)
hoje = agora.date().isoformat()


def dia_com_vagas(tipo, pular=0):
    achados = 0
    for i in range(1, 15):
        d = (agora + timedelta(days=i)).date().isoformat()
        v = g("recepcao", f"/vagas?data={d}&tipo={tipo}").json()
        if v and datetime.fromisoformat(v[0]["inicio"]) - agora > timedelta(hours=30):
            if achados == pular:
                return d, v
            achados += 1
    raise RuntimeError("sem vagas")


# ---------------- portal do paciente
r = g("paciente", "/portal/consultas")
ok("paciente", "consultar próprios agendamentos", r.status_code == 200 and r.json() and "token" not in r.json()[0], f"{len(r.json())} itens")
d_den, v_den = dia_com_vagas("dentista")
r = g("paciente", f"/portal/vagas?data={d_den}&tipo=dentista")
ok("paciente", "consultar vagas", r.status_code == 200 and r.json(), f"{d_den}: {len(r.json())}")
vagas = r.json()
r = p("paciente", "/portal/consultas", {"vaga_id": vagas[0]["id"]})
ok("paciente", "agendar", r.status_code == 201, r.status_code)
cid = r.json()["id"]
r = p("paciente", f"/portal/consultas/{cid}/acao", {"acao": "confirmar"})
ok("paciente", "confirmar presença", r.json().get("status") == "CONFIRMADA", r.json().get("status"))
d2, v2 = dia_com_vagas("dentista", 1)
r = p("paciente", f"/portal/consultas/{cid}/remarcacao", {"vaga_id": v2[0]["id"]})
ok("paciente", "remarcar", r.status_code == 200 and r.json()["vaga_id"] == v2[0]["id"], r.status_code)
cid = r.json()["id"]
r = p("paciente", f"/portal/consultas/{cid}/acao", {"acao": "cancelar"})
ok("paciente", "cancelar", r.json().get("status") == "CANCELADA", r.json().get("status"))
r = p("paciente", "/portal/lista-espera", {"tipo_profissional": "enfermeiro"})
ok("paciente", "entrar na lista de espera", r.status_code == 201, r.status_code)
ok("paciente", "entrada duplicada -> 409", p("paciente", "/portal/lista-espera", {"tipo_profissional": "enfermeiro"}).status_code == 409)

# aceite e recusa pelo próprio paciente: prioridade 1 em dentista e cancelamentos sucessivos
pid1 = g("recepcao", "/pacientes?busca=Maria Aparecida").json()[0]["id"]
pid2 = g("recepcao", "/pacientes?busca=João Pedro").json()[0]["id"]


def oferta_para(usuario, pid):
    r = p("recepcao", "/lista-espera", {"paciente_id": pid, "tipo_profissional": "dentista", "prioridade": 1})
    assert r.status_code == 201, r.text
    d, v = dia_com_vagas("dentista", 1)
    outro = g("recepcao", "/pacientes?busca=Teresa").json()[0]["id"]
    novo = p("recepcao", "/consultas", {"vaga_id": v[-1]["id"], "paciente_id": outro}).json()
    of = p("recepcao", f"/consultas/{novo['id']}/cancelamento").json()["oferta_lista_espera"]
    for _ in range(6):
        minhas = g(usuario, "/portal/lista-espera").json()
        m = [x for x in minhas if x["tipo_profissional"] == "dentista" and x["oferta_id"]]
        if m:
            return m[0]["oferta_id"]
        of = p("recepcao", f"/ofertas/{of['id']}/recusa").json()["proxima_oferta"]
    return None


o = oferta_para("paciente", pid1)
r = p("paciente", f"/portal/ofertas/{o}/aceite")
ok("paciente", "aceitar vaga oferecida", r.status_code == 200 and r.json().get("origem_lista_espera") is True, r.status_code)
ok("paciente", "contrato: aceite pelo portal devolve 200 (equipe devolve 201)", r.status_code == 200, r.status_code)
o = oferta_para("paciente2", pid2)
ok("paciente", "paciente não responde oferta de outro -> 404", p("paciente", f"/portal/ofertas/{o}/recusa").status_code == 404)
r = p("paciente2", f"/portal/ofertas/{o}/recusa")
ok("paciente", "recusar vaga oferecida", r.json() == {"status": "RECUSADA"}, r.json())

for texto in ("como agendar consulta?", "qual é minha próxima consulta?", "quantas vezes faltei?",
              "quantos agendamentos eu fui", "onde fica a unidade?", "estou com febre", "xyzqwp"):
    r = p("paciente", "/portal/assistente", {"texto": texto}).json()
    ok("assistente", texto, "resposta" in r, f"modo={r['modo']} acao={r['acao']} :: {r['resposta'][:90]}")

# ---------------- isolamento
alheias = g("paciente2", "/portal/consultas").json()
ok("isolamento", "paciente não altera consulta de outro", p("paciente", f"/portal/consultas/{alheias[0]['id']}/acao", {"acao": "cancelar"}).status_code == 404)
ok("isolamento", "paciente não remarca consulta de outro", p("paciente", f"/portal/consultas/{alheias[0]['id']}/remarcacao", {"vaga_id": vagas[0]["id"]}).status_code == 404)
for path in ("/pacientes", f"/consultas?data={hoje}", f"/consultas/{alheias[0]['id']}", "/tarefas", "/auditoria"):
    ok("isolamento", f"paciente GET {path} -> 403", g("paciente", path).status_code == 403)

# ---------------- recepção
novo = {"cns": "799999999999901", "nome": "Pessoa Ficticia Fase Um", "telefone": "11900000001", "microarea": "Estrelas"}
r = p("recepcao", "/pacientes", novo)
ok("recepcao", "cadastrar paciente", r.status_code == 201, r.status_code)
pnovo = r.json()["id"]
ok("recepcao", "cadastro duplicado -> 409", p("recepcao", "/pacientes", novo).status_code == 409)
ok("recepcao", "buscar paciente", len(g("recepcao", "/pacientes?busca=Ficticia").json()) == 1)
ok("recepcao", "consultar agenda do dia", g("recepcao", f"/consultas?data={d_den}").status_code == 200)
d_med, v_med = dia_com_vagas("medico", 1)
body = {"vaga_id": v_med[-1]["id"], "paciente_id": pnovo}
r1 = p("recepcao", "/consultas", body, {"Idempotency-Key": "fase01-a"})
r2 = p("recepcao", "/consultas", body, {"Idempotency-Key": "fase01-a"})
ok("recepcao", "agendar + idempotência", (r1.status_code, r2.status_code) == (201, 200) and r1.json()["id"] == r2.json()["id"], f"{r1.status_code}/{r2.status_code}")
cm = r1.json()["id"]
r = p("recepcao", f"/consultas/{cm}/remarcacao", {"vaga_id": v_med[-2]["id"]})
ok("recepcao", "remarcar", r.status_code == 200, r.status_code)
cm = r.json()["id"]
r = p("recepcao", f"/consultas/{cm}/cancelamento")
ok("recepcao", "cancelar", r.json()["consulta"]["status"] == "CANCELADA")
ok("recepcao", "cancelar de novo -> 409", p("recepcao", f"/consultas/{cm}/cancelamento").status_code == 409)

# presença e falta (usa a consulta já iniciada do seed e abre horário próximo)
todas = g("recepcao", f"/consultas?data={hoje}").json()
iniciadas = [x for x in todas if x["status"] == "AGENDADA" and datetime.fromisoformat(x["inicio"]) <= agora]
if iniciadas:
    r = p("recepcao", f"/consultas/{iniciadas[0]['id']}/presenca", {"compareceu": False})
    ok("recepcao", "registrar falta", r.json().get("status") == "FALTOU", r.json().get("status"))
else:
    ok("recepcao", "registrar falta", False, "sem consulta iniciada hoje")
ini = (agora + timedelta(minutes=12)).replace(second=0)
fim = ini + timedelta(minutes=10)
if ini.date() == fim.date() == agora.date():
    r = p("gerente", "/agendas", {"profissional_id": 1, "data": hoje, "inicio": f"{ini:%H:%M}", "fim": f"{fim:%H:%M}", "duracao_min": 10})
    livres = [v for v in g("recepcao", f"/vagas?data={hoje}").json() if v["inicio"] == ini.isoformat()]
    cp = p("recepcao", "/consultas", {"vaga_id": livres[0]["id"], "paciente_id": pnovo}).json()
    r = p("recepcao", f"/consultas/{cp['id']}/presenca", {"compareceu": True})
    ok("recepcao", "registrar presença", r.json().get("status") == "COMPARECEU", r.json())
else:
    print("   presença não testada: janela cruza a meia-noite")

ts = g("recepcao", "/tarefas").json()
ok("recepcao", "fila de tarefas", ts, f"{[(t['id'], t['tipo']) for t in ts]}")
for t in ts:
    if t["tipo"] == "REMARCAR" and t["consulta_id"]:
        dt_, vv = dia_com_vagas("enfermeiro", 1)
        r = p("recepcao", f"/tarefas/{t['id']}/conclusao", {"resultado": "remarcou", "vaga_id": vv[-1]["id"]})
        ok("recepcao", "tarefa REMARCAR -> remarcou", r.status_code == 200, r.status_code)
    elif t["tipo"] == "LIGAR":
        r = p("recepcao", f"/tarefas/{t['id']}/conclusao", {"resultado": "confirmou"})
        ok("recepcao", "tarefa LIGAR -> confirmou", r.status_code in (200, 409), f"{r.status_code} {r.json().get('title', '')}")
    elif t["tipo"] == "RESPONDER":
        r = p("recepcao", f"/tarefas/{t['id']}/conclusao", {"resultado": "respondido"})
        ok("recepcao", "tarefa RESPONDER -> respondido", r.status_code == 200, r.status_code)
ok("recepcao", "recepção não vê indicadores -> 403", g("recepcao", f"/indicadores?inicio={hoje}&fim={hoje}").status_code == 403)
ok("recepcao", "recepção não processa lembretes -> 403", p("recepcao", "/jobs/lembretes").status_code == 403)
ok("recepcao", "ler lista de espera", g("recepcao", "/lista-espera").status_code == 200)

# ---------------- profissional
dias = [(agora + timedelta(days=i)).date().isoformat() for i in range(0, 6)]
nomes = set()
for d in dias:
    r = g("profissional", f"/profissional/agenda?data={d}")
    nomes |= {x["profissional"] for x in r.json()}
ok("profissional", "só a própria agenda", nomes == {"Dra. Ana Souza"}, nomes)
for path in ("/pacientes", f"/consultas?data={hoje}", "/portal/consultas", f"/faltosos?inicio={hoje}&fim={hoje}"):
    ok("profissional", f"GET {path} -> 403", g("profissional", path).status_code == 403)
ok("profissional", "FHIR negado -> 403", c.get("/fhir/Patient/1", headers=T["profissional"]).status_code == 403)

# ---------------- gestor
ini30 = (agora - timedelta(days=30)).date().isoformat()
fim7 = (agora + timedelta(days=15)).date().isoformat()
k = g("gerente", f"/indicadores?inicio={ini30}&fim={fim7}").json()
ok("gerente", "indicadores", "absenteismo_pct" in k, {x: k[x] for x in k if x != "por_profissional"})
r = p("gerente", "/profissionais", {"nome": "Prof Ficticio Fase Um", "tipo": "medico"})
ok("gerente", "cadastrar profissional", r.status_code == 201)
fut = (agora + timedelta(days=40)).date().isoformat()
r = p("gerente", "/agendas", {"profissional_id": r.json()["id"], "data": fut, "inicio": "08:00", "fim": "09:00"})
ok("gerente", "abrir agenda", r.status_code == 201 and r.json()["vagas_criadas"] == 3, r.json())
ok("gerente", "auditoria", len(g("gerente", "/auditoria?limit=5").json()) == 5)

# ---------------- ACS
r = g("acs", f"/faltosos?inicio={ini30}&fim={fim7}")
ok("acs", "faltosos por microárea", r.status_code == 200 and r.json(), [(x["microarea"], len(x["faltosos"])) for x in r.json()])
ok("acs", "telefone mascarado", "*****" in r.json()[0]["faltosos"][0]["telefone"])
for path in ("/pacientes", f"/consultas?data={hoje}", "/tarefas"):
    ok("acs", f"GET {path} -> 403", g("acs", path).status_code == 403)

# ---------------- lembretes / link / FHIR
r = p("gerente", "/jobs/lembretes")
ok("lembretes", "processar prévias", r.status_code == 200, f"enviados={len(r.json()['enviados'])} tarefas={r.json()['tarefas_criadas']}")
tok = None
for d in dias:
    for x in g("recepcao", f"/consultas?data={d}").json():
        if x["status"] == "AGENDADA" and datetime.fromisoformat(x["inicio"]) > agora:
            tok = x["token"]
if tok:
    ok("link", "ver dados mínimos sem login", c.get(f"{V}/confirmacoes/{tok}").status_code == 200, c.get(f"{V}/confirmacoes/{tok}").json())
    r = c.post(f"{V}/confirmacoes/{tok}", json={"acao": "confirmar"})
    ok("link", "confirmar sem login", r.json().get("status") == "CONFIRMADA")
for path in ("/fhir/Patient/1", "/fhir/Practitioner/1", "/fhir/Schedule/1", f"/fhir/Slot?date={d_den}",
             f"/fhir/Appointment?date={d_den}", "/fhir/Appointment?status=waitlist"):
    r = c.get(path, headers=T["integracao"])
    ok("fhir", path, r.status_code == 200 and r.headers["content-type"].startswith("application/fhir+json"), r.status_code)


# ---------------- IA: classificação e segurança das ações
def cria(n, tipo="medico", pular=2):
    tel = f"119111100{n:02d}"
    pid = p("recepcao", "/pacientes", {"cns": f"7888888888888{n:02d}", "nome": f"Ficticio IA {n}", "telefone": tel}).json()["id"]
    d, v = dia_com_vagas(tipo, pular)
    r = p("recepcao", "/consultas", {"vaga_id": v[0]["id"], "paciente_id": pid})
    assert r.status_code == 201, r.text
    return tel, r.json()["id"]


casos = [("sim, vou sim", "CONFIRMOU"), ("não vou poder ir", "PEDIR_CANCELAMENTO"),
         ("dá pra mudar pra quinta?", "TAREFA_REMARCAR"), ("talvez", "TAREFA_RESPONDER"),
         ("preciso levar exame?", "TAREFA_RESPONDER")]
for n, (texto, esperado) in enumerate(casos, 1):
    tel, cons = cria(n)
    r = p("integracao", "/mensagens/recebidas", {"telefone": tel, "texto": texto}).json()
    st = g("recepcao", f"/consultas/{cons}").json()["status"]
    ok("ia", f"'{texto}' -> {esperado}", r["acao"] == esperado, f"acao={r['acao']} conf={r['interpretacao']['confianca']} status={st}")

tel, c1 = cria(20, "medico", 2)
pid = g("recepcao", "/pacientes?busca=Ficticio IA 20").json()[0]["id"]
d, v = dia_com_vagas("dentista", 2)
p("recepcao", "/consultas", {"vaga_id": v[1]["id"], "paciente_id": pid})
r = p("integracao", "/mensagens/recebidas", {"telefone": tel, "texto": "sim"}).json()
ok("ia", "duas consultas futuras -> AMBIGUA", r["acao"] == "AMBIGUA", r["acao"])

a = p("integracao", "/mensagens/recebidas", {"telefone": "11922220001", "texto": "oi, quero marcar"}).json()
b = p("integracao", "/mensagens/recebidas", {"telefone": "11922220002", "texto": "oi, preciso de ajuda"}).json()
ok("ia", "2 números desconhecidos geram 2 tarefas distintas", a["tarefa_id"] != b["tarefa_id"], f"tarefa_id {a['tarefa_id']} e {b['tarefa_id']}")

falhas = [x for x in resultados if not x[2]]
print(f"\nTOTAL={len(resultados)} OK={len(resultados) - len(falhas)} FALHA={len(falhas)}")
for f in falhas:
    print("  ", f[0], "|", f[1])
