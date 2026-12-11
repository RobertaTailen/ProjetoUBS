"""Avaliação do classificador de intenção (gera os números do model card).

Uso:  python -m ml.avaliar
Validação cruzada estratificada 5 x 10 repetições: cada exemplo é testado por um
modelo que não o viu no treino.
"""
import json
import sys
from collections import Counter

import numpy as np
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.model_selection import RepeatedStratifiedKFold

from app.ia import INTENCOES, LIMIAR, carregar_exemplos, novo_modelo


def avaliar(repeticoes: int = 10, semente: int = 42) -> dict:
    textos, rotulos = carregar_exemplos()
    X, y = np.array(textos, dtype=object), np.array(rotulos)
    verdade, previsto, confianca = [], [], []
    for treino, teste in RepeatedStratifiedKFold(n_splits=5, n_repeats=repeticoes, random_state=semente).split(X, y):
        m = novo_modelo().fit(X[treino], y[treino])
        p = m.predict_proba(X[teste])
        classes = np.array(m.classes_)
        verdade += list(y[teste]); previsto += list(classes[p.argmax(1)]); confianca += list(p.max(1))
    verdade, previsto, confianca = np.array(verdade), np.array(previsto), np.array(confianca)

    auto = np.array([prev in LIMIAR and conf >= LIMIAR[prev] for prev, conf in zip(previsto, confianca)])
    acoes = np.isin(previsto, ["confirmar", "cancelar"]) & auto
    cancel_errado = ((previsto == "cancelar") & auto & (verdade != "cancelar")).sum()
    confirm_errado = ((previsto == "confirmar") & auto & (verdade != "confirmar")).sum()
    n = len(verdade)
    return {
        "exemplos": len(textos),
        "por_classe": dict(Counter(rotulos)),
        "avaliacoes": int(n),
        "acuracia": round(accuracy_score(verdade, previsto), 3),
        "f1_macro": round(f1_score(verdade, previsto, average="macro"), 3),
        "matriz_confusao": {"ordem": list(INTENCOES),
                            "valores": confusion_matrix(verdade, previsto, labels=list(INTENCOES)).tolist()},
        "limiares": LIMIAR,
        "acoes_sem_tarefa_pct": round(100 * acoes.mean(), 1),
        "precisao_intencoes_sem_tarefa_pct": round(100 * (verdade[acoes] == previsto[acoes]).mean(), 1),
        "intencoes_cancelar_incorretas_por_mil": round(1000 * cancel_errado / n, 1),
        "intencoes_confirmar_incorretas_por_mil": round(1000 * confirm_errado / n, 1),
        "enviadas_para_recepcao_pct": round(100 * (~acoes).mean(), 1),
        "cobertura_confirmar_pct": round(100 * (acoes & (previsto == "confirmar") & (verdade == "confirmar")).sum()
                                         / (verdade == "confirmar").sum(), 1),
        "cobertura_cancelar_pct": round(100 * (acoes & (previsto == "cancelar") & (verdade == "cancelar")).sum()
                                        / (verdade == "cancelar").sum(), 1),
    }


if __name__ == "__main__":
    r = avaliar()
    json.dump(r, sys.stdout, ensure_ascii=False, indent=2)
    print()
