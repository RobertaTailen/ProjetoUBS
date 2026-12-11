"""Mede, no conjunto de avaliação separado do treino, o classificador e as AÇÕES executadas pela API.

Uso:  python -m ml.avaliar_acoes
Cada mensagem vai para um paciente sintético com uma única consulta futura, num banco temporário.
Para comparar com outra versão do código: python ml/avaliar_acoes.py --raiz CAMINHO_DA_VERSAO
"""
import argparse
import csv
import json
import os
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

CONJUNTO = Path(__file__).resolve().parent / "avaliacao_independente.csv"
AGORA = datetime(2027, 1, 11, 8, 0)


def executar(raiz: Path) -> list[dict]:
    sys.path.insert(0, str(raiz))
    with tempfile.TemporaryDirectory() as pasta:
        os.environ.update(AGENDAUBS_DB=str(Path(pasta) / "avaliacao.db"), AGENDAUBS_AUTO_SEED="0",
                          AGENDAUBS_WORKER="0", AGENDAUBS_DEMO="1")
        from fastapi.testclient import TestClient

        from app import auth, db
        from app.main import app, relogio

        exemplos = list(csv.DictReader(open(CONJUNTO, encoding="utf-8")))
        app.dependency_overrides[relogio] = lambda: AGORA
        with TestClient(app) as cli:
            con = db.conectar()
            with con:
                prof = con.execute("INSERT INTO profissionais (nome, tipo) VALUES ('Prof Sintetico','medico')").lastrowid
                for i, _ in enumerate(exemplos):
                    pac = con.execute("INSERT INTO pacientes (cns, nome, telefone, criado_em) VALUES (?,?,?,?)",
                                      (f"8{i:014d}", f"Pessoa {i}", f"119{i:08d}", AGORA.isoformat())).lastrowid
                    inicio = AGORA + timedelta(days=3, minutes=i)
                    vaga = con.execute("INSERT INTO vagas (profissional_id, inicio, fim) VALUES (?,?,?)",
                                       (prof, inicio.isoformat(), (inicio + timedelta(minutes=1)).isoformat())).lastrowid
                    con.execute("INSERT INTO consultas (vaga_id, paciente_id, status, canal_origem, token, criada_em) "
                                "VALUES (?,?,'AGENDADA','recepcao',?,?)", (vaga, pac, f"aval-{i}", AGORA.isoformat()))
            con.close()
            cab = {"Authorization": "Bearer " + auth.emitir_token("integracao", "integracao")[0]}
            linhas = []
            for i, e in enumerate(exemplos):
                r = cli.post("/api/v1/mensagens/recebidas", headers=cab,
                             json={"telefone": f"119{i:08d}", "texto": e["texto"]})
                r.raise_for_status()
                d = r.json()
                linhas.append({**e, "previsto": d["interpretacao"]["intencao_provavel"],
                               "confianca": d["interpretacao"]["confianca"], "acao": d["acao"],
                               "tarefa": d["tarefa_id"] is not None})
        app.dependency_overrides.clear()
    return linhas


def metricas(linhas: list[dict]) -> dict:
    from sklearn.metrics import accuracy_score, confusion_matrix, precision_recall_fscore_support

    from app.ia import INTENCOES

    y, p = [l["intencao"] for l in linhas], [l["previsto"] for l in linhas]
    prec, rec, f1, n = precision_recall_fscore_support(y, p, labels=list(INTENCOES), zero_division=0)
    total = len(linhas)
    confirmou = [l for l in linhas if l["acao"] == "CONFIRMOU"]
    pediu = [l for l in linhas if l["acao"] == "PEDIR_CANCELAMENTO"]
    autom = confirmou + pediu
    certas = sum(l["intencao"] == "confirmar" for l in confirmou) + sum(l["intencao"] == "cancelar" for l in pediu)

    def pct(a, b):
        return round(100 * a / b, 1) if b else None

    def entre(rotulo, acao):
        grupo = [l for l in linhas if l["intencao"] == rotulo]
        return pct(sum(l["acao"] == acao for l in grupo), len(grupo))

    return {
        "exemplos": total,
        "classificador": {
            "acuracia": round(accuracy_score(y, p), 3),
            "por_classe": {c: {"precisao": round(float(prec[i]), 3), "recall": round(float(rec[i]), 3),
                               "f1": round(float(f1[i]), 3), "exemplos": int(n[i])} for i, c in enumerate(INTENCOES)},
            "f1_macro": round(float(f1.mean()), 3),
            "matriz_confusao": {"ordem": list(INTENCOES),
                                "valores": confusion_matrix(y, p, labels=list(INTENCOES)).tolist()},
        },
        "acoes": {
            "confirmacoes_executadas": len(confirmou),
            "confirmacoes_indevidas": sum(l["intencao"] != "confirmar" for l in confirmou),
            "confirmacoes_indevidas_pct_das_mensagens": pct(sum(l["intencao"] != "confirmar" for l in confirmou), total),
            "precisao_confirmacoes_pct": pct(sum(l["intencao"] == "confirmar" for l in confirmou), len(confirmou)),
            "cancelamentos_executados": 0,   # a API nunca cancela por mensagem; só envia o link
            "pedidos_de_cancelamento": len(pediu),
            "pedidos_de_cancelamento_indevidos": sum(l["intencao"] != "cancelar" for l in pediu),
            "precisao_acoes_automaticas_pct": pct(certas, len(autom)),
            "confirmar_atendidos_pct": entre("confirmar", "CONFIRMOU"),
            "cancelar_atendidos_pct": entre("cancelar", "PEDIR_CANCELAMENTO"),
            "remarcar_atendidos_pct": entre("remarcar", "TAREFA_REMARCAR"),
            "encaminhadas_a_pessoa_pct": pct(sum(l["tarefa"] for l in linhas), total),
        },
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--raiz", type=Path, default=Path(__file__).resolve().parent.parent)
    ap.add_argument("--detalhes", action="store_true", help="lista os erros de ação")
    args = ap.parse_args()
    linhas = executar(args.raiz.resolve())
    saida = metricas(linhas)
    if args.detalhes:
        certo = {"CONFIRMOU": "confirmar", "PEDIR_CANCELAMENTO": "cancelar", "TAREFA_REMARCAR": "remarcar"}
        saida["acoes_erradas"] = [f"{l['texto']!r}: esperado {l['intencao']}, ação {l['acao']}"
                                  for l in linhas if l["acao"] in certo and certo[l["acao"]] != l["intencao"]]
    json.dump(saida, sys.stdout, ensure_ascii=False, indent=1)
    print()
