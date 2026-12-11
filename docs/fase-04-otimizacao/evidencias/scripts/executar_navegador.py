"""Sobe servidor exclusivo em banco descartável e executa o roteiro Edge headless."""
import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import httpx

RAIZ = Path(__file__).resolve().parents[4]
PASTA = Path(tempfile.mkdtemp(prefix="elosaude-fase04-ui-"))
BANCO = PASTA / "sintetico.db"
assert BANCO.resolve().is_relative_to(PASTA.resolve())
with socket.socket() as s:
    s.bind(("127.0.0.1", 0))
    porta = s.getsockname()[1]
simulado = "--simulado" in sys.argv
router_mode = "--router" in sys.argv
env = {**os.environ, "AGENDAUBS_DB": str(BANCO), "AGENDAUBS_DEMO": "1", "AGENDAUBS_AUTO_SEED": "1",
       "AGENDAUBS_WORKER": "0", "AGENDAUBS_AI_ENABLED": "1" if simulado else "0", "AGENDAUBS_AI_PROVIDER": "simulado" if simulado else "lmstudio", "AGENDAUBS_AI_MODEL": "", "AGENDAUBS_AI_TOOLS_ENABLED": "1" if simulado else "0", "ELOSAUDE_TOOLS_UI": "1" if simulado else "0", "ELOSAUDE_TEST_URL": f"http://127.0.0.1:{porta}",
       "AGENDAUBS_AI_ROUTER_ENABLED": "1" if router_mode else "0", "ELOSAUDE_ROUTER_UI": "1" if router_mode else "0",
       "PYTHONUTF8": "1"}
oculto = getattr(subprocess, "CREATE_NO_WINDOW", 0)
log = (PASTA / "servidor.txt").open("w", encoding="utf-8")
servidor = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(porta)],
                            cwd=RAIZ, env=env, stdout=log, stderr=log, creationflags=oculto)
try:
    for _ in range(100):
        try:
            if httpx.get(env["ELOSAUDE_TEST_URL"] + "/openapi.json", timeout=1, trust_env=False).status_code == 200:
                break
        except httpx.HTTPError:
            pass
        time.sleep(.2)
    else:
        raise RuntimeError("Servidor não iniciou")
    print("Banco sintético separado; servidor em loopback.", flush=True)
    resultado = subprocess.run([sys.executable, "-X", "utf8", str(Path(__file__).with_name("ui.py"))],
                               cwd=RAIZ, env=env, creationflags=oculto, capture_output=True, text=True, encoding="utf-8")
    print(resultado.stdout, flush=True)
    if resultado.stderr:
        print(resultado.stderr, file=sys.stderr, flush=True)
    raise SystemExit(resultado.returncode)
finally:
    servidor.terminate()
    servidor.wait(timeout=15)
    log.close()
