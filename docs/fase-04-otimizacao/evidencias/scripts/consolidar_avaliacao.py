"""Recontagem sem novas gerações. Preserva bruto e a revisão da coluna A."""
import hashlib
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(RAIZ))
from ml.avaliar_roteamento import resumir

PASTA = Path(__file__).resolve().parents[1]
def ler(nome):
    return json.loads((PASTA/nome).read_text(encoding="utf-8"))
adicional = ler("avaliacao-real.json")
revisao_a = ler("avaliacao-real-a-revisao.json")
historico = ler("avaliacao-real-historica.json")
colunas = {"A": revisao_a["A"], "B": adicional["B"], "C": adicional["C"]}
saida = {"natureza": "avaliação interna sintética, sem independência; mesma referência e casos por comparação",
    "adicional": {k: resumir(v["detalhes"]) for k, v in colunas.items()},
    "historico": {k: resumir(historico[k]["detalhes"]) for k in ("A", "B", "C")},
    "fontes_sha256": {n: hashlib.sha256((PASTA/n).read_bytes()).hexdigest() for n in (
        "avaliacao-real.json", "avaliacao-real-a-revisao.json", "avaliacao-real-historica.json")},
    "revisoes": "A primeira coluna A restringia indevidamente candidatos em H19/H20. Somente A foi repetida após correção; C não mudou. Recusas agora excluem emergência; recontagem dos mesmos eventos, sem geração ou alteração de rótulos.",
    "chamadas_evitadas_adicional": colunas["A"]["chamadas_modelo"]-colunas["C"]["chamadas_modelo"],
    "reducao_chamadas_adicional_pct": 100*(1-colunas["C"]["chamadas_modelo"]/colunas["A"]["chamadas_modelo"]),
    "limites": "Fixture vazia para agenda, FAQ real. Fundamentação estrutural não demonstra relevância semântica. Parâmetros extraídos por Python nas três estratégias, não pelo modelo. Limites e autorização são idênticos; não houve novo teste de Tool Calling nativo."}
(PASTA/"comparacao-consolidada.json").write_text(json.dumps(saida, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
print(json.dumps({k: v for k, v in saida.items() if k not in ("adicional", "historico")}, ensure_ascii=False, indent=2))
