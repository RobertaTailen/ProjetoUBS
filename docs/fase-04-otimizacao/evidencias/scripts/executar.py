"""Captura UTF-8 e código real do processo, sem redirecionamento Unicode do PowerShell 5."""
import subprocess
import sys
from pathlib import Path

destino = Path(sys.argv[1])
with destino.open("w", encoding="utf-8") as log:
    resultado = subprocess.run([sys.executable, "-X", "utf8", *sys.argv[2:]], stdout=log, stderr=subprocess.STDOUT)
raise SystemExit(resultado.returncode)
