"""Cobertura do código da baseline, preservando também o relatório bruto ampliado."""
import json
import subprocess
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[4]
PASTA = Path(__file__).resolve().parents[1]
BASE = "cdfcbd3c94c75434698f666f4de6c632b06acc27"
originais = set(subprocess.check_output(["git", "ls-tree", "-r", "--name-only", BASE, "app", "ml"], cwd=RAIZ, text=True).splitlines())
dados = json.loads((PASTA/"cobertura-baseline.json").read_text(encoding="utf-8"))
arquivos = {n.replace("\\", "/"): d for n, d in dados["files"].items()}
def contar(prefixos):
    grupo = [d["summary"] for n, d in arquivos.items() if n in originais and any(n.startswith(p) for p in prefixos)]
    cobertas = sum(d["covered_lines"] for d in grupo)
    total = sum(d["num_statements"] for d in grupo)
    return {"cobertas": cobertas, "instrucoes": total, "percentual": 100*cobertas/total}
resultado = {"baseline": BASE, "testes": 658, "avisos": 12, "segundos": 754.13,
    "app": contar(["app/"]), "app_ml": contar(["app/", "ml/"]),
    "relatorio_bruto": dados["totals"],
    "novos_arquivos_incluidos_no_bruto": sorted(n for n in arquivos if n not in originais),
    "ocorrencia": "Gate bruto de cobertura falhou pois arquivos novos, ainda nao importados, foram criados durante a execucao. Os 658 testes passaram. Recontagem usa somente caminhos existentes no commit inicial; originais nao foram editados antes do fim da suite. Nao e nova execucao."}
(PASTA/"baseline-verificada.json").write_text(json.dumps(resultado, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
print(json.dumps(resultado, ensure_ascii=False, indent=2))
