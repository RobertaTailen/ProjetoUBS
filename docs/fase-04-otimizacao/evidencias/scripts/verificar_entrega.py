"""Contratos, preservação e correspondência do código testado; somente leituras de originais."""
import hashlib
import json
import subprocess
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[4]
PASTA = Path(__file__).resolve().parents[1]
TESTADO = "bae69737e3374b5d34ef6e5a904ff2c17cc768f7"
def gravar(nome, dados):
    (PASTA/nome).write_text(json.dumps(dados, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
def git(*args):
    return subprocess.check_output(["git", *args], cwd=RAIZ, text=True).strip()
antes = json.loads((RAIZ/"docs/fase-04/evidencias/openapi-final.json").read_text(encoding="utf-8"))
depois = json.loads((PASTA/"openapi-final.json").read_text(encoding="utf-8"))
def operacoes(doc):
    return {(p, m) for p, metodos in doc["paths"].items() for m in metodos if m in ("get", "post", "put", "patch", "delete", "options", "head")}
a, b = operacoes(antes), operacoes(depois)
fhir_a = {p: v for p, v in antes["paths"].items() if p.startswith("/fhir")}
fhir_b = {p: v for p, v in depois["paths"].items() if p.startswith("/fhir")}
gravar("contrato-comparacao.json", {"operacoes_antes": len(a), "operacoes_depois": len(b),
    "removidas": sorted(a-b), "acrescentadas": sorted(b-a), "fhir_paths_respostas_identicos": fhir_a == fhir_b,
    "painel_novos_campos_opcionais": sorted(set(depois["components"]["schemas"]["PainelFerramentas"]["properties"])-set(antes["components"]["schemas"]["PainelFerramentas"]["properties"])),
    "campos_obrigatorios_painel_preservados": antes["components"]["schemas"]["PainelFerramentas"]["required"] == depois["components"]["schemas"]["PainelFerramentas"]["required"]})
estado = json.loads((PASTA/"estado-inicial.json").read_text(encoding="utf-8"))
arquivos = [{"path": d["Path"], "sha256": hashlib.sha256(Path(d["Path"]).read_bytes()).hexdigest().upper(),
    "preservado": hashlib.sha256(Path(d["Path"]).read_bytes()).hexdigest().upper() == d["Hash"].upper()} for d in estado["arquivos"]]
gravar("preservacao-final.json", {"arquivos": arquivos, "todos_preservados": all(d["preservado"] for d in arquivos)})
branches = []
for linha in estado["branches"]:
    digest, ref = linha.split()
    if ref.endswith("/feature/hybrid-ai-optimization"):
        continue
    atual = git("rev-parse", ref)
    branches.append({"ref": ref, "inicial": digest, "atual": atual, "preservada": digest == atual})
gravar("preservacao-branches.json", branches)
gravar("codigo-testado.json", {"commit": TESTADO, "correspondencia": {p: git("rev-parse", TESTADO+":"+p) == git("rev-parse", "HEAD:"+p) for p in ("app", "tests", "ml")},
    "alteracoes_nao_commitadas": git("diff", "--name-only", "--", "app", "tests", "ml"),
    "corpus_adicional_preservado_desde_congelamento": not git("diff", "52b630c", "--", "ml/avaliacao_roteamento.json")})
print(json.dumps({"operacoes": [len(a), len(b)], "fhir_identico": fhir_a == fhir_b,
                  "originais_preservados": all(d["preservado"] for d in arquivos),
                  "branches_preservadas": all(d["preservada"] for d in branches)}))
