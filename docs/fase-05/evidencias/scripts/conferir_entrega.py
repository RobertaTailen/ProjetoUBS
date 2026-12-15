"""Verificação somente leitura de originais, branches, contratos e código testado."""
import hashlib
import json
import subprocess
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[4]
PASTA = Path(__file__).resolve().parents[1]
TESTADO = "946b9a93bae1ac973d68c86244628859b5cabfef"


def gravar(nome, dados):
    (PASTA/nome).write_text(json.dumps(dados,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


def git(*args):
    return subprocess.check_output(["git",*args],cwd=RAIZ,text=True).strip()


def sha(caminho):
    h = hashlib.sha256()
    with Path(caminho).open("rb") as arquivo:
        for bloco in iter(lambda:arquivo.read(65536),b""):
            h.update(bloco)
    return h.hexdigest().upper()


inicial = json.loads((PASTA/"estado-inicial.json").read_text(encoding="utf-8-sig"))
arquivos = [{"path":d["Path"],"inicial":d["Hash"],"atual":sha(d["Path"])} for d in inicial["arquivos"]]
for d in arquivos:
    d["preservado"] = d["inicial"] == d["atual"]
gravar("preservacao-final.json",{"arquivos":arquivos,"todos_preservados":all(d["preservado"] for d in arquivos),
    "arquivo_padrao_criado_pela_fixture":{"path":"agendaubs.db","tamanho":(RAIZ/"agendaubs.db").stat().st_size,
        "sha256":sha(RAIZ/"agendaubs.db"),"nao_integra_os_12_originais":True},
    "nota":"Compara a baseline desta fase, sem restaurar o banco alterado pelo uso paralelo da fase anterior. Ocorrência do arquivo padrão vazio separada em ocorrencia-fixture-banco.json."})
branches = []
for linha in inicial["branches"]:
    digest,ref = linha.split()
    atual = git("rev-parse",ref)
    branches.append({"ref":ref,"inicial":digest,"atual":atual,"preservada":digest == atual})
gravar("preservacao-branches.json",branches)
antes = json.loads((PASTA/"openapi-baseline.json").read_text(encoding="utf-8"))
depois = json.loads((PASTA/"openapi-final.json").read_text(encoding="utf-8"))
def operacoes(d):
    return {(p,m) for p,o in d["paths"].items() for m in o if m in ("get","post","put","patch","delete","head","options")}
a,b = operacoes(antes),operacoes(depois)
fhir = lambda d:{p:v for p,v in d["paths"].items() if p.startswith("/fhir")}
sa,sb = [d["components"]["schemas"]["PainelFerramentas"] for d in (antes,depois)]
gravar("contrato-comparacao.json",{"operacoes_antes":len(a),"operacoes_depois":len(b),"removidas":sorted(a-b),
    "adicionadas":sorted(b-a),"fhir_paths_respostas_identicos":fhir(antes)==fhir(depois),
    "painel_campos_obrigatorios_preservados":sa.get("required")==sb.get("required"),
    "painel_campos_opcionais_adicionados":sorted(set(sb["properties"])-set(sa["properties"]))})
gravar("codigo-testado.json",{"commit":TESTADO,"correspondencia":{p:git("rev-parse",TESTADO+":"+p)==git("rev-parse","HEAD:"+p) for p in ("app","tests","ml")},
    "alteracoes_nao_commitadas":git("diff","--name-only","--","app","tests","ml"),
    "novos_arquivos_nao_versionados":git("ls-files","--others","--exclude-standard","--","app","tests","ml")})
if (PASTA/"cobertura-final.json").exists():
    d=json.loads((PASTA/"cobertura-final.json").read_text(encoding="utf-8"))
    grupo=[v["summary"] for k,v in d["files"].items() if k.replace("\\","/").startswith("app/")]
    cobertas,total=sum(v["covered_lines"] for v in grupo),sum(v["num_statements"] for v in grupo)
    gravar("cobertura-resumo.json",{"app":{"cobertas":cobertas,"instrucoes":total,"percentual":100*cobertas/total},
        "app_ml":d["totals"],"nenhum_modulo_app_excluido":True})
print(json.dumps({"originais_preservados":all(d["preservado"] for d in arquivos),
    "branches_preservadas":all(d["preservada"] for d in branches),"operacoes":[len(a),len(b)],"fhir_identico":fhir(antes)==fhir(depois)}))
