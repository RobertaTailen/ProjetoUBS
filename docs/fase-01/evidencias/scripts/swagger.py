import os
import subprocess
import sys
import threading
import time
from pathlib import Path

SP = Path(__file__).parent
sys.path.insert(0, os.getcwd())
os.environ.update(AGENDAUBS_DB=str(SP / "swagger.db"), AGENDAUBS_AUTO_SEED="0")
import uvicorn

from app.main import app

spec = app.openapi()
ops = [(p, m, o) for p, v in spec["paths"].items() for m, o in v.items()]
sem_schema = [1 for _, _, o in ops if not any((r.get("content", {}).get("application/json", {}).get("schema") or {})
              for k, r in o["responses"].items() if k.startswith("2"))]
com_erro = [1 for _, _, o in ops if any(k in o["responses"] for k in ("401", "403", "404", "409"))]
print(f"operações={len(ops)} sem schema de resposta 2xx={len(sem_schema)} que documentam 401/403/404/409={len(com_erro)} "
      f"securitySchemes={bool(spec.get('components', {}).get('securitySchemes'))}")

srv = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=8000, log_level="warning"))
t = threading.Thread(target=srv.run, daemon=True)
t.start()
while not srv.started:
    time.sleep(0.2)
r = subprocess.run([r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", "--headless=new", "--disable-gpu",
                    f"--user-data-dir={SP / 'edge-swagger'}", "--window-size=1280,900", "--virtual-time-budget=15000",
                    f"--screenshot={SP / 'telas' / '13-swagger.png'}", "http://127.0.0.1:8000/docs"],
                   capture_output=True, timeout=60)
print("captura:", (SP / "telas" / "13-swagger.png").exists())
srv.should_exit = True
t.join(10)
