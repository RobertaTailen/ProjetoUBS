"""Somente GET de metadados no servidor local; nunca carrega ou baixa modelos."""
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import httpx

url = "http://127.0.0.1:1234/api/v0/models"
try:
    with httpx.Client(trust_env=False, follow_redirects=False, timeout=5) as cliente:
        resposta = cliente.get(url)
        resposta.raise_for_status()
        dados = resposta.json()
    modelos = [{k: item.get(k) for k in ("id", "state", "type", "quantization", "max_context_length", "loaded_context_length")}
        for item in dados.get("data", [])]
    r = {"url_local":url,"data":datetime.now(ZoneInfo("America/Sao_Paulo")).isoformat(),
        "somente_leitura":True,"modelos":modelos}
except (httpx.HTTPError, ValueError):
    r = {"url_local":url,"disponivel":False,"somente_leitura":True}
Path(__file__).resolve().parents[1].joinpath("modelo-local.json").write_text(
    json.dumps(r,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(json.dumps(r,ensure_ascii=False))
