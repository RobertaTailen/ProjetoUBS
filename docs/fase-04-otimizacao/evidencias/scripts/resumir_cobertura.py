"""Resumo da suíte final, sem excluir módulos novos."""
import json
from pathlib import Path

PASTA = Path(__file__).resolve().parents[1]
d = json.loads((PASTA/"cobertura-final.json").read_text(encoding="utf-8"))
app = [v["summary"] for n, v in d["files"].items() if n.replace("\\", "/").startswith("app/")]
cobertas, instrucoes = sum(v["covered_lines"] for v in app), sum(v["num_statements"] for v in app)
r = {"app": {"cobertas": cobertas, "instrucoes": instrucoes, "percentual": 100*cobertas/instrucoes},
     "total_app_ml": d["totals"], "filtro": "somente para apresentar app separadamente; nenhum módulo app excluído"}
(PASTA/"cobertura-resumo.json").write_text(json.dumps(r, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
print(json.dumps(r, ensure_ascii=False, indent=2))
