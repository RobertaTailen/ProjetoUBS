"""IA do EloSaúde: entende a resposta do paciente ao lembrete (RF-090).

Classificador de intenção em quatro classes: confirmar, cancelar, remarcar, outro.
- Modelo: TF-IDF de n-gramas de caracteres (tolera erro de digitação: "vo sim",
  "nao", "confirmadíssimo") + regressão logística. Pequeno, rápido e explicável.
- Treinado ao iniciar a aplicação, a partir de ml/intencoes.csv (exemplos sintéticos).
- Perguntas sobre horário/data são incluídas como exemplos negativos de remarcação.
- A IA só age sozinha quando tem confiança alta; no resto, cria tarefa para a
  recepção (ADR-07: humano no circuito).
"""
import csv
import unicodedata
from functools import lru_cache
from pathlib import Path


DADOS = Path(__file__).resolve().parents[2] / "ml" / "intencoes.csv"
VERSAO = "intencao-v2"
INTENCOES = ("confirmar", "cancelar", "remarcar", "outro")

# Limiares de confiança para agir sem humano (ver ml/avaliar.py e o model card).
# Cancelar exige mais certeza: cancelar por engano custa mais que confirmar por engano.
LIMIAR = {"confirmar": 0.70, "cancelar": 0.80, "remarcar": 0.50}


def normalizar(texto: str) -> str:
    """Minúsculas e sem acento: 'NÃO' e 'nao' viram a mesma coisa."""
    sem_acento = unicodedata.normalize("NFKD", texto.lower())
    return "".join(c for c in sem_acento if not unicodedata.combining(c)).strip()


def carregar_exemplos(caminho: Path = DADOS) -> tuple[list[str], list[str]]:
    with open(caminho, encoding="utf-8") as f:
        linhas = list(csv.DictReader(f))
    return [l["texto"] for l in linhas], [l["intencao"] for l in linhas]


def novo_modelo():
    # Normalização e guardrails não precisam carregar a pilha estatística.
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    return make_pipeline(
        TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True, preprocessor=normalizar),
        LogisticRegression(C=10, max_iter=3000, class_weight="balanced"),
    )


@lru_cache(maxsize=1)
def modelo():
    textos, rotulos = carregar_exemplos()
    return novo_modelo().fit(textos, rotulos)


def interpretar(texto: str) -> dict:
    """Devolve a intenção mais provável, a confiança e se a IA pode agir sozinha."""
    m = modelo()
    probs = m.predict_proba([texto[:500]])[0]
    classes = list(m.classes_)
    i = int(probs.argmax())
    intencao, confianca = classes[i], float(probs[i])
    automatico = intencao in LIMIAR and confianca >= LIMIAR[intencao]
    return {
        "intencao": intencao if automatico or intencao == "outro" else "incerta",
        "intencao_provavel": intencao,
        "confianca": round(confianca, 3),
        "automatico": automatico,
        "probabilidades": {c: round(float(p), 3) for c, p in zip(classes, probs)},
        "modelo": VERSAO,
    }
