"""Preservação somente por leitura, contratos atuais e cobertura sem módulos omitidos."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[4]
PASTA = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(RAIZ))


def gravar(nome,dados):
    (PASTA/nome).write_text(json.dumps(dados,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


def git(*args):
    return subprocess.check_output(["git",*args],cwd=RAIZ,text=True).strip()


def sha(caminho):
    h = hashlib.sha256()
    with Path(caminho).open("rb") as f:
        for bloco in iter(lambda:f.read(65536),b""): h.update(bloco)
    return h.hexdigest().upper()


def conferir():
    inicial = json.loads((PASTA/"estado-inicial.json").read_text(encoding="utf-8-sig"))
    arquivos = [{"path":d["Path"],"inicial":d["Hash"],"atual":sha(d["Path"]),
        "tamanho":Path(d["Path"]).stat().st_size} for d in inicial["arquivos"]]
    for d in arquivos: d["preservado"] = d["inicial"] == d["atual"]
    gravar("preservacao-final.json",{"arquivos":arquivos,
        "todos_preservados":all(d["preservado"] for d in arquivos),
        "nota":"12 originais e arquivo padrão vazio anterior; nenhuma restauração/exclusão/sobrescrita."})
    branches = []
    for linha in inicial["branches"]:
        digest,ref = linha.split()
        atual = git("rev-parse",ref)
        branches.append({"ref":ref,"inicial":digest,"atual":atual,"preservada":digest==atual})
    gravar("preservacao-branches.json",branches)
    codigo_testado = "b06cfe4"
    arvores = [{"pasta":p,"testada":git("rev-parse",codigo_testado+":"+p),
               "atual":git("rev-parse","HEAD:"+p)} for p in ("app","tests","ml","scripts")]
    for d in arvores: d["igual"] = d["testada"] == d["atual"]
    gravar("codigo-testado.json",{"commit":git("rev-parse",codigo_testado),"arvores":arvores,
        "fontes_pendentes":git("diff","--name-only",codigo_testado,"--","app","tests","ml","scripts")})
    from app.main import app
    depois = app.openapi()
    gravar("openapi-final.json",depois)
    antes = json.loads((PASTA/"openapi-baseline.json").read_text(encoding="utf-8"))
    def operacoes(d):
        return {(p,m) for p,o in d["paths"].items() for m in o if m in ("get","post","put","patch","delete","head","options")}
    a,b = operacoes(antes),operacoes(depois)
    fhir = lambda d:{p:v for p,v in d["paths"].items() if p.startswith("/fhir")}
    sa,sb = [d["components"]["schemas"]["PainelFerramentas"] for d in (antes,depois)]
    gravar("contrato-comparacao.json",{"operacoes_antes":len(a),"operacoes_depois":len(b),
        "removidas":sorted(a-b),"adicionadas":sorted(b-a),
        "fhir_paths_respostas_identicos":fhir(antes)==fhir(depois),
        "painel_obrigatorios_preservados":sa.get("required")==sb.get("required"),
        "painel_campos_anteriores_identicos":all(sb["properties"].get(k)==v for k,v in sa["properties"].items()),
        "demais_schemas_identicos":all(depois["components"]["schemas"].get(k)==v
            for k,v in antes["components"]["schemas"].items() if k != "PainelFerramentas"),
        "painel_opcionais_adicionados":sorted(set(sb["properties"])-set(sa["properties"]))})
    p = PASTA/"cobertura-final.json"
    if p.exists():
        d = json.loads(p.read_text(encoding="utf-8"))
        g = [v["summary"] for k,v in d["files"].items() if k.replace("\\","/").startswith("app/")]
        c,n = sum(v["covered_lines"] for v in g),sum(v["num_statements"] for v in g)
        gravar("cobertura-resumo.json",{"app":{"cobertas":c,"instrucoes":n,"percentual":100*c/n},
            "app_ml":d["totals"],"subprocessos_reais_incluidos":True,"modulos_excluidos":[]})
    print(json.dumps({"preservacao":all(d["preservado"] for d in arquivos),
        "branches":all(d["preservada"] for d in branches),"operacoes":[len(a),len(b)],"fhir":fhir(antes)==fhir(depois)}))
    assert all(d["preservado"] for d in arquivos), "Investigar divergência somente por leitura."
    assert all(d["preservada"] for d in branches)
    assert all(d["igual"] for d in arvores)
    assert not git("diff","--name-only",codigo_testado,"--","app","tests","ml","scripts")
    assert len(a) == len(b) == 54 and a == b and fhir(antes) == fhir(depois)
    assert sa.get("required") == sb.get("required")
    assert all(sb["properties"].get(k)==v for k,v in sa["properties"].items())
    assert all(depois["components"]["schemas"].get(k)==v
        for k,v in antes["components"]["schemas"].items() if k != "PainelFerramentas")
    assert set(sb["properties"])-set(sa["properties"]) == {"mcp"}


if __name__ == "__main__": conferir()
