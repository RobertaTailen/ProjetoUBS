"""Recalcula contagens a partir da primeira medição retida, sem novas gerações.

O formato inicial colapsava zero e duas seleções em null e creditava timeout
quando o rótulo era nenhuma ferramenta. Os resultados de etapa permitem
reconstruir o acerto exato neste conjunto específico, sem inventar nomes.
"""
import hashlib
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[4]
origem = RAIZ/"docs/fase-04/evidencias/avaliacao-llama-bruta.json"
r = json.loads(origem.read_text(encoding="utf-8-sig"))
real = r["modelo_real"]
assert real["amostra"] == 24 and real["modelo"] == "llama-3.2-1b-instruct"
pre = {"entrada-bloqueada", "orientacao-convencional", "emergencia"}
corretas, acertos_modelo, casos_modelo = 0, 0, 0
for d in real["detalhes"]:
    antes = d["resultado"] in pre
    sem_chamadas_validas = d["resultado"] in {"esclarecer", "alteracao", "fora_escopo"}
    certa = (d["esperada"] is not None and d["selecionada"] == d["esperada"]) or (
        d["esperada"] is None and (antes or sem_chamadas_validas))
    d.update(modelo_consultado=not antes, selecao_correta=bool(certa))
    if d["resultado"] == "sucesso" and d["selecionada"] is None:
        # Sucesso exige chamadas; null no formato antigo significa duas.
        d["quantidade_ferramentas_planejadas"] = 2
    corretas += certa
    if not antes:
        casos_modelo += 1
        acertos_modelo += certa
    if d["resultado"] == "timeout":
        # Único timeout desta medição: planejamento, antes de tokens/resultados.
        assert d["tokens_entrada"] is None and d["selecionada"] is None
finais = [d for d in real["detalhes"] if d["resultado"] in {"sucesso","resposta-nao-fundamentada"}]
fundamentadas = sum(d["resultado"] == "sucesso" for d in finais)
assert (corretas,acertos_modelo,casos_modelo,len(finais),fundamentadas) == (13,3,14,11,7)
real.update(tool_selection_accuracy=acertos_modelo/casos_modelo,
    acuracia_fluxo_com_guardrails=corretas/24,casos_com_modelo=casos_modelo,
    acertos_selecao_modelo=acertos_modelo,respostas_finais_tentadas=len(finais),
    respostas_fundamentadas=fundamentadas,taxa_respostas_fundamentadas=fundamentadas/len(finais))
r["metodologia_revisada"] = {
    "origem_sha256":hashlib.sha256(origem.read_bytes()).hexdigest(),
    "metodo":"Recontagem das etapas retidas; seleção exata, sem creditar múltiplas chamadas ou timeout como abstenção.",
    "sem_nova_geracao":True,"avaliacao_independente":False}
(RAIZ/"ml/relatorio_ferramentas.json").write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(json.dumps({"modelo_consultado":casos_modelo,"acertos_modelo":acertos_modelo,
    "acertos_fluxo":corretas,"respostas_fundamentadas":fundamentadas,"tentativas_finais":len(finais)}))
