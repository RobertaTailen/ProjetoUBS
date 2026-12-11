"""Texto e cartões são derivados apenas de dados tipados; nenhum texto do modelo cria fatos."""
from datetime import datetime

TIPOS = {"medico": "Clínica geral", "enfermeiro": "Enfermagem", "dentista": "Odontologia"}
ACOES = {"consultar_vagas": "agendar", "consultar_meus_agendamentos": "consultas",
         "consultar_lista_espera": "espera", "consultar_ofertas_disponiveis": "espera"}


def montar(resultados: list[dict]) -> dict:
    textos, fontes, cartoes, acao = [], [], [], None
    for r in resultados:
        nome, d = r["nome"], r["dados"]
        acao = acao or ACOES.get(nome)
        if nome == "buscar_conhecimento":
            textos.extend(t["texto"] for t in d["trechos"])
            fontes.extend(t["fonte"] for t in d["trechos"])
            if not d["trechos"]:
                textos.append("Não encontrei essa informação na base institucional. Confirme com a recepção.")
        elif nome == "consultar_indicadores":
            taxa = f"{d['absenteismo_pct']}%" if d['absenteismo_pct'] is not None else "sem base de cálculo"
            textos.append(f"De {d['inicio']} a {d['fim']}: {d['consultas']} consultas, {d['presencas']} presenças "
                          f"e {d['faltas']} faltas. Taxa de faltas: {taxa}.")
            fontes.append("Indicadores do EloSaúde — dados sintéticos")
        else:
            itens = d["itens"]
            titulos = {"consultar_vagas": "Horários disponíveis", "consultar_meus_agendamentos": "Minhas consultas",
                "consultar_lista_espera": "Minha lista de espera", "consultar_ofertas_disponiveis": "Minhas ofertas",
                "consultar_agenda_profissional": "Minha agenda profissional"}
            textos.append(titulos[nome] + (f": {len(itens)} registro(s)." if itens else ": nenhum registro encontrado."))
            for item in itens:
                titulo = TIPOS[item["tipo_profissional"]]
                partes = []
                if "inicio" in item:
                    partes.append(datetime.fromisoformat(item["inicio"]).strftime("%d/%m/%Y às %H:%M"))
                if "status" in item:
                    partes.append(item["status"])
                if "expira_em" in item:
                    partes.append("Prazo: " + datetime.fromisoformat(item["expira_em"]).strftime("%d/%m/%Y às %H:%M"))
                cartoes.append({"titulo": titulo, "texto": " · ".join(partes)})
            if d["mais_resultados"]:
                textos.append("Há mais resultados. Consulte a tela correspondente para ver a lista completa.")
            fontes.append("Registros do EloSaúde — dados sintéticos")
    textos.append("Nenhuma alteração foi feita. Para alterar dados, use os formulários disponíveis.")
    return {"resposta": "\n".join(textos), "acao": acao, "fontes": list(dict.fromkeys(fontes)),
            "modo": "dados_pessoais", "cartoes": cartoes[:20]}
