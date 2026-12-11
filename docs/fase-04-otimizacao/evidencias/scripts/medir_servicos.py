"""Medição HTTP sequencial do router sobre SQLite sintético; nenhuma inferência."""
import json
import math
import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import httpx

RAIZ = Path(__file__).resolve().parents[4]
SAIDA = Path(__file__).resolve().parents[1]
TEMP = Path(tempfile.mkdtemp(prefix="elosaude-router-http-"))
with socket.socket() as s:
    s.bind(("127.0.0.1", 0))
    porta = s.getsockname()[1]
env = {**os.environ, "AGENDAUBS_DB": str(TEMP/"sintetico.db"), "AGENDAUBS_DEMO": "1",
       "AGENDAUBS_AUTO_SEED": "1", "AGENDAUBS_WORKER": "0", "AGENDAUBS_AI_ROUTER_ENABLED": "1",
       "AGENDAUBS_AI_ENABLED": "0", "AGENDAUBS_AI_TOOLS_ENABLED": "0"}
log = (TEMP/"servidor.txt").open("w", encoding="utf-8")
processo = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(porta)],
    cwd=RAIZ, env=env, stdout=log, stderr=log, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
try:
    with httpx.Client(base_url=f"http://127.0.0.1:{porta}", trust_env=False, timeout=10) as c:
        for _ in range(100):
            try:
                if c.get("/openapi.json").status_code == 200: break
            except httpx.HTTPError:
                pass
            time.sleep(.2)
        else:
            raise RuntimeError("Servidor sintético não iniciou")
        tokens = {}
        for perfil in ("paciente", "profissional", "gerente"):
            r = c.post("/api/v1/auth/login", json={"login": perfil, "senha": perfil+"123"})
            r.raise_for_status()
            tokens[perfil] = {"Authorization": "Bearer "+r.json()["token"]}
        casos = [("paciente", "Minhas consultas"), ("paciente", "Vagas com dentista amanhã à tarde"),
                 ("paciente", "Minha lista de espera"), ("paciente", "Minhas ofertas"),
                 ("paciente", "Quais documentos levar?"), ("gerente", "Indicadores deste mês"),
                 ("profissional", "Minha agenda profissional amanhã")]
        medicoes = []
        for rodada in range(5):
            for perfil, texto in casos:
                inicio = time.perf_counter()
                r = c.post("/api/v1/assistente", json={"texto": texto}, headers=tokens[perfil])
                duracao = (time.perf_counter()-inicio)*1000
                r.raise_for_status()
                assert r.json()["modo"] == "dados_pessoais", r.text
                medicoes.append({"rodada": rodada, "perfil": perfil, "latencia_http_ms": duracao})
        painel = c.get("/api/v1/ia/ferramentas", headers=tokens["gerente"]).json()
        tempos = sorted(m["latencia_http_ms"] for m in medicoes)
        doc = c.get("/openapi.json").json()
        (SAIDA/"openapi-final.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
        resultado = {"natureza": "uso local efetivo de backend e SQLite com dados sintéticos; sem LLM",
            "amostra": len(tempos), "media_ms": sum(tempos)/len(tempos),
            "p95_ms": tempos[math.ceil(.95*len(tempos))-1], "inclui": "HTTP, autenticação, serviço, executor, SQLite e auditoria; não inclui login/inicialização",
            "metricas_router": painel["roteamento"], "medicoes": medicoes}
        (SAIDA/"latencia-http.json").write_text(json.dumps(resultado, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
        print(json.dumps({k: v for k, v in resultado.items() if k not in ("metricas_router", "medicoes")}, ensure_ascii=False))
finally:
    processo.terminate()
    processo.wait(timeout=15)
    log.close()
