"""Normaliza apenas logs encerrados; conserva hashes e omite tokens sintéticos de falhas."""
import hashlib
import json
import re
from pathlib import Path

pasta = Path(__file__).resolve().parents[1]
destino = pasta/"normalizacao-evidencias.json"
anterior = json.loads(destino.read_text(encoding="utf-8")) if destino.exists() else None
registros = []
for arquivo in sorted(pasta.glob("*.txt")):
    bruto = arquivo.read_bytes()
    texto = bruto.decode("utf-8-sig")
    texto, redacoes = re.subn(r"Bearer [^\s\x27\x22]+", "Bearer [TOKEN-SINTETICO-OMITIDO]", texto)
    novo = ("\n".join(l.rstrip() for l in texto.splitlines()).rstrip("\n")+"\n").encode("utf-8")
    if novo != bruto:
        arquivo.write_bytes(novo)
    registros.append({"arquivo":arquivo.name,"sha256_antes":hashlib.sha256(bruto).hexdigest(),
        "sha256_depois":hashlib.sha256(novo).hexdigest(),"redacoes_tokens":redacoes})
destino.write_text(json.dumps({"operacao":"UTF-8/LF, remoção de espaços e linhas vazias finais e fragmentos de tokens sintéticos; conteúdo diagnóstico e resultados preservados",
    "arquivos":registros,"etapa_anterior":anterior},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
