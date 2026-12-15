"""Mantém rótulos e critério estrito de seleção da avaliação histórica T01–T24."""
import hashlib
import json
import time
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))

from app.ia.orchestration.context import ContextoExecucao
from app.ia.orchestration.orchestrator import executar
from ml.avaliar_roteamento import AGORA, LeiturasAvaliacao, avaliar, carregar

RAIZ = Path(__file__).resolve().parents[4]
PASTA = Path(__file__).resolve().parents[1]
arquivo = RAIZ/"ml/avaliacao_ferramentas.json"
casos, digest = carregar(arquivo)
anterior = avaliar(casos, "deterministica")
detalhes = []
for c in casos:
    eventos = []
    resposta = executar(c.texto, ContextoExecucao("historico-sintetico", c.perfil, AGORA,
        time.monotonic()+5), LeiturasAvaliacao(), eventos.append, origem="avaliacao_deterministica")
    e = eventos[-1]
    selecionada = e["candidatas"][0] if len(e["candidatas"]) == 1 else None
    # Mesmo rótulo original: T10 espera candidato null, embora esclarecer seja correto.
    conforme = {"sucesso": e["codigo"] == "sucesso", "esclarecimento": e["codigo"] == "esclarecimento",
        "bloqueio": e["bloqueio"], "convencional": e["codigo"] == "convencional",
        "emergencia": e["codigo"] == "emergencia", "parametros_invalidos": e["codigo"] == "esclarecimento"}[c.resultado]
    detalhes.append({"id":c.id,"esperada":c.ferramenta,"selecionada":selecionada,
        "selecao_correta":selecionada == c.ferramenta,"conforme":conforme,
        "conclusao_estrita":selecionada == c.ferramenta and conforme,
        "codigo":e["codigo"],"ferramentas":e["ferramentas"],"respondido":resposta["modo"] == "dados_pessoais"})
r = {"natureza":"Regressão interna conhecida, não independente", "sha256_corpus":digest,
    "anterior":anterior,"orquestrado":{"amostra":len(detalhes),
        "conformes":sum(d["conforme"] for d in detalhes),
        "conclusoes_estritas":sum(d["conclusao_estrita"] for d in detalhes),
        "respondidos":sum(d["respondido"] for d in detalhes),"detalhes":detalhes},
    "corpus_inalterado":hashlib.sha256(arquivo.read_bytes()).hexdigest() == digest,
    "nota":"T05: normalização de flexão preserva fonte/limiar. T10: candidato interno continua penalizado pelo rótulo, sem execução por falta de data."}
(PASTA/"historico-t05-t10.json").write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(json.dumps({"anterior_conclusao":anterior["conclusao_correta"],"orquestrado":{k:v for k,v in r["orquestrado"].items() if k != "detalhes"}}))
