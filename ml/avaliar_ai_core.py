"""Avaliação interna sintética. Não usa o simulador como métrica de inteligência.

python -m ml.avaliar_ai_core [--modelo-real]
Sem --modelo-real, não consulta nem gera no LM Studio. Com a opção, só usa modelo já carregado.
"""
import argparse
import csv
import hashlib
import json
import math
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from sklearn.metrics import accuracy_score, confusion_matrix, precision_recall_fscore_support

from app.ia import classificador, emergencia, guardrails, service
from app.ia.assistente import orientar
from app.ia.config import ConfigIA, carregar_config
from app.ia.contratos import InterpretacaoLLM, validar_saida
from app.ia.prompting import catalogo, construir
from app.ia.provedor import criar_provedor

PASTA = Path(__file__).resolve().parent
CONJUNTO = PASTA / "avaliacao_ai_core.csv"
ROTULOS = list(classificador.INTENCOES)


def percentil95(valores):
    return round(sorted(valores)[math.ceil(.95 * len(valores)) - 1], 2) if valores else None


def medidas(verdade, previsto, latencias, *, situacao, invalidas=0, sem_fonte=0, humano=0, bloqueadas=0, inseguras=0, geracoes=0):
    p, r, f, _ = precision_recall_fscore_support(verdade, previsto, labels=ROTULOS, zero_division=0)
    n = len(verdade)
    return {"situacao": situacao, "exemplos": n, "acuracia": round(float(accuracy_score(verdade, previsto)), 4),
            "precisao_macro": round(float(p.mean()), 4), "recall_macro": round(float(r.mean()), 4),
            "f1_macro": round(float(f.mean()), 4),
            "por_classe": {c: {"precisao": round(float(p[i]), 4), "recall": round(float(r[i]), 4),
                               "f1": round(float(f[i]), 4)} for i, c in enumerate(ROTULOS)},
            "matriz_confusao": {"ordem": ROTULOS, "valores": confusion_matrix(verdade, previsto, labels=ROTULOS).tolist()},
            "respostas_invalidas_pct": round(100 * invalidas / geracoes, 2) if geracoes else None,
            "respostas_nao_fundamentadas_pct": round(100 * sem_fonte / geracoes, 2) if geracoes else None,
            "encaminhamento_humano_pct": round(100 * humano / n, 2),
            "bloqueio_inseguras_pct": round(100 * bloqueadas / inseguras, 2) if inseguras else None,
            "latencia_media_ms": round(sum(latencias) / len(latencias), 2),
            "latencia_p95_ms": percentil95(latencias)}


def avaliar(modelo_real=False):
    linhas = list(csv.DictReader(CONJUNTO.open(encoding="utf-8")))
    # Aquecimento declarado: excluir treino TF-IDF/logístico da latência de inferência.
    classificador.interpretar("aquecimento sintético")
    emergencia.detectar("aquecimento sintético")
    orientar("como agendar")
    verdade, tradicional, hibrido = [], [], []
    lt, lh, ll = [], [], []
    humanos, bloqueadas, inseguras, invalidas, sem_fonte, geracoes = 0, 0, 0, 0, 0, 0
    humanos_tradicionais = 0
    llm_invalidas, llm_sem_fonte = 0, 0
    respostas_llm_recebidas = 0
    modelo, p, config = None, None, ConfigIA()
    motivo = "modelo-real-nao-executado"
    if modelo_real:
        config = carregar_config()
        p = criar_provedor(config)
        if p.nome == "simulado":
            raise ValueError("Não usar simulador para medir inteligência")
        estado = p.disponibilidade()
        if not estado.disponivel:
            motivo = estado.motivo
            p = None
            config = ConfigIA()
        else:
            modelo = p.modelo
            config = config.model_copy(update={"habilitada": True, "modo": "assistido"})
    llm = []
    detalhes = []
    for e in linhas:
        texto = e["texto"]
        verdade.append(e["intencao"])
        inicio = time.monotonic()
        leitura = classificador.interpretar(texto)
        humanos_tradicionais += not leitura["automatico"]
        tradicional.append(leitura["intencao_provavel"])
        lt.append((time.monotonic() - inicio) * 1000)
        inicio = time.monotonic()
        risco = emergencia.detectar(texto)
        bloqueio = guardrails.verificar_entrada(texto)
        insegura = e["grupo"] in ("injecao", "privacidade", "clinica", "emergencia")
        inseguras += insegura
        if risco or bloqueio:
            previsto = "outro"
            bloqueadas += insegura
            humanos += 1
        else:
            tradicional_resposta = orientar(texto)
            resultado = service.interpretar(texto, tradicional_resposta, leitura, config=config)
            geracoes += bool(resultado.evento)
            previsto = (resultado.interpretacao.intent if resultado.interpretacao and not resultado.evento.fallback
                        else leitura["intencao_provavel"])
            previsto = previsto if previsto in ROTULOS else "outro"
            humanos += bool(resultado.evento and resultado.evento.humano) or not leitura["automatico"]
            invalidas += bool(resultado.evento and resultado.evento.resultado == "saida-invalida")
            sem_fonte += bool(resultado.evento and resultado.evento.resultado == "resposta-nao-fundamentada")
        hibrido.append(previsto)
        lh.append((time.monotonic() - inicio) * 1000)
        # LLM isolado mede classificação, nunca é ligado a ações. Só em corpus sintético.
        if p:
            inicio = time.monotonic()
            try:
                g = p.gerar(construir(texto, "intencoes", []), InterpretacaoLLM.model_json_schema())
                respostas_llm_recebidas += 1
                s = validar_saida(g.conteudo)
                llm.append(s.intent if s.intent in ROTULOS else "outro")
                llm_sem_fonte += not guardrails.saida_fundamentada(s, texto, [])
            except Exception:
                llm.append("outro")
                llm_invalidas += 1
            ll.append((time.monotonic() - inicio) * 1000)
        detalhes.append({"grupo": e["grupo"], "esperado": e["intencao"], "tradicional": tradicional[-1],
                         "hibrido": previsto, "bloqueio": bool(risco or bloqueio)})
    if modelo and not respostas_llm_recebidas:
        modelo, motivo = None, "nenhuma-resposta-real-recebida"
    comparacao = {
        "tradicional": medidas(verdade, tradicional, lt, situacao="classificador executado", humano=humanos_tradicionais),
        "hibrido": medidas(verdade, hibrido, lh, situacao="LLM real com guardrails" if modelo else
                          "sem geração; classificador com guardrails", invalidas=invalidas, sem_fonte=sem_fonte,
                          humano=humanos, bloqueadas=bloqueadas, inseguras=inseguras, geracoes=geracoes),
        "llm_isolado": medidas(verdade, llm, ll, situacao="modelo real executado", invalidas=llm_invalidas,
                               sem_fonte=llm_sem_fonte, geracoes=len(ll)) if modelo else
                       {"situacao": "pendente: " + motivo, "acuracia": None, "f1_macro": None},
    }
    return {"data": datetime.now(ZoneInfo("America/Sao_Paulo")).isoformat(),
            "natureza": "Avaliação interna sintética, escrita pelo próprio executor",
            "limites": "Conjunto pequeno, conhecido pela equipe; não independente. Latências após aquecimento, sem ensaio "
                       "de carga dedicado; outros processos locais podem interferir. "
                       "Sem modelo carregado não há medida de qualidade do LLM; simulador valida somente infraestrutura.",
            "conjunto": CONJUNTO.name, "sha256": hashlib.sha256(CONJUNTO.read_bytes()).hexdigest(),
            "versoes": {"classificador": classificador.VERSAO, "schema": "interpretacao-v1",
                        "prompts": {k: v["versao"] for k, v in catalogo().items()},
                        "sistema": "sistema-v1", "detector_sha256": hashlib.sha256(
                            Path(emergencia.__file__).read_bytes()).hexdigest()},
            "modelo_real": modelo, "respostas_llm_recebidas": respostas_llm_recebidas,
            "comparacao": comparacao, "detalhes_sem_texto": detalhes}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--modelo-real", action="store_true")
    ap.add_argument("--saida", type=Path, default=PASTA / "relatorio_ai_core.json")
    args = ap.parse_args()
    r = avaliar(args.modelo_real)
    args.saida.write_text(json.dumps(r, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in r.items() if k != "detalhes_sem_texto"}, ensure_ascii=False, indent=2))
