"""Business case do AgendaUBS: premissas explícitas -> consultas e custo por mês.

Premissas marcadas H são hipóteses do cenário fictício; troque pelos dados da UBS real.
Uso: python -m negocio.business_case
"""
import json

P = {
    "consultas_agendadas_mes": 1800,        # H: 3 equipes de Saúde da Família
    "absenteismo_atual": 0.28,               # H, dentro da faixa de 25-30% da literatura
    "absenteismo_meta": 0.18,                # meta M1
    "cancelamentos_avisados": 0.05,          # H: quem já avisa hoje (vaga hoje não é reaproveitada)
    "reaproveitamento": 0.60,                # meta M2
    "custo_por_consulta": 117.03,            # R$, Esteio/RS 2022 (absorção parcial)
    "lembretes_por_consulta": 2,             # 48h e 24h
    "preco_whatsapp_utility": 0.035,         # R$/mensagem, tabela Meta Brasil (out/2026)
    "preco_whatsapp_service": 0.035,         # R$/resposta após as 1.000 gratuitas do mês
    "respostas_gratuitas_mes": 1000,
    "taxa_resposta": 0.60,                   # H
    "sem_whatsapp": 0.20,                    # H: recebem SMS
    "preco_sms": 0.08,                       # H: preço típico de SMS em volume
    "hospedagem_mes": 150.0,                 # H: nuvem pequena no Brasil
}


def calcular(p=P) -> dict:
    n = p["consultas_agendadas_mes"]
    faltas_evitadas = n * (p["absenteismo_atual"] - p["absenteismo_meta"])
    # Conservador: quem deixou de faltar passou a cancelar, e só 60% das vagas são reaproveitadas
    # Otimista: quem deixou de faltar comparece
    cancel_hoje = n * p["cancelamentos_avisados"] * p["reaproveitamento"]
    conservador = faltas_evitadas * p["reaproveitamento"] + cancel_hoje
    otimista = faltas_evitadas + cancel_hoje
    whatsapp = n * (1 - p["sem_whatsapp"])
    custo = {
        "whatsapp_lembretes": whatsapp * p["lembretes_por_consulta"] * p["preco_whatsapp_utility"],
        "whatsapp_respostas": max(0, whatsapp * p["taxa_resposta"] - p["respostas_gratuitas_mes"]) * p["preco_whatsapp_service"],
        "sms": n * p["sem_whatsapp"] * p["lembretes_por_consulta"] * p["preco_sms"],
        "hospedagem": p["hospedagem_mes"],
    }
    custo_total = sum(custo.values())
    r = lambda x: round(x, 2)
    return {
        "faltas_hoje_mes": round(n * p["absenteismo_atual"]),
        "faltas_meta_mes": round(n * p["absenteismo_meta"]),
        "consultas_recuperadas_mes": {"conservador": round(conservador), "otimista": round(otimista)},
        "consultas_recuperadas_ano": {"conservador": round(conservador * 12), "otimista": round(otimista * 12)},
        "capacidade_recuperada_mes_reais": {"conservador": r(conservador * p["custo_por_consulta"]),
                                             "otimista": r(otimista * p["custo_por_consulta"])},
        "capacidade_recuperada_ano_reais": {"conservador": r(conservador * p["custo_por_consulta"] * 12),
                                             "otimista": r(otimista * p["custo_por_consulta"] * 12)},
        "custo_operacao_mes": {k: r(v) for k, v in custo.items()} | {"total": r(custo_total)},
        "retorno_por_real": {"conservador": round(conservador * p["custo_por_consulta"] / custo_total),
                             "otimista": round(otimista * p["custo_por_consulta"] / custo_total)},
        "premissas": p,
    }


if __name__ == "__main__":
    print(json.dumps(calcular(), ensure_ascii=False, indent=2))
