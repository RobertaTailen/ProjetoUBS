"""Regras de negócio do AgendaUBS (funções puras, sem banco de dados).

Cada função cita a regra (RN-xx) ou o requisito (RF-xxx) que implementa,
para manter a rastreabilidade com o documento de requisitos (SRS).
"""
from datetime import datetime, timedelta

# Estados da consulta (seção 6 do SRS)
AGENDADA = "AGENDADA"
CONFIRMADA = "CONFIRMADA"
COMPARECEU = "COMPARECEU"
FALTOU = "FALTOU"
CANCELADA = "CANCELADA"

ATIVOS = (AGENDADA, CONFIRMADA)

TRANSICOES = {
    AGENDADA: {CONFIRMADA, COMPARECEU, FALTOU, CANCELADA},
    CONFIRMADA: {COMPARECEU, FALTOU, CANCELADA},
    COMPARECEU: set(),
    FALTOU: set(),
    CANCELADA: set(),
}

# Parâmetros (hipóteses "H" do SRS — ajuste após validar com a UBS)
LEMBRETES_HORAS = {"48h": 48, "24h": 24}       # RN-04
ANTECEDENCIA_LISTA_ESPERA_H = 24               # RN-05
VALIDADE_OFERTA_H = 2                          # RF-031
JANELA_PENDENTE_CONFIRMACAO_H = 12
PRESENCA_ANTES_MIN = 30                        # RN-07
TIPOS_PROFISSIONAL = ("medico", "enfermeiro", "dentista")
CANAIS = ("sms", "whatsapp")
NOME_UNIDADE = "UBS Fátima"


def pode_transicionar(de: str, para: str) -> bool:
    """Máquina de estados da consulta (seção 6)."""
    return para in TRANSICOES.get(de, set())


def horarios_lembrete(inicio: datetime, agora: datetime) -> list[tuple[str, datetime]]:
    """RN-04: lembretes 48h e 24h antes; só os que ainda estão no futuro."""
    return [
        (tipo, inicio - timedelta(hours=h))
        for tipo, h in LEMBRETES_HORAS.items()
        if inicio - timedelta(hours=h) > agora
    ]


def oferece_para_lista_espera(inicio: datetime, agora: datetime) -> bool:
    """RN-05: só oferece à lista de espera se faltam 24h ou mais."""
    return inicio - agora >= timedelta(hours=ANTECEDENCIA_LISTA_ESPERA_H)


def pendente_confirmacao(status: str, inicio: datetime, agora: datetime) -> bool:
    """Consulta agendada e não confirmada, com início nas próximas 12 horas."""
    falta = inicio - agora
    return status == AGENDADA and timedelta(0) < falta <= timedelta(hours=JANELA_PENDENTE_CONFIRMACAO_H)


def pode_registrar(compareceu: bool, inicio: datetime, agora: datetime) -> bool:
    """RN-07: presença a partir de 30 min antes; falta só depois do horário."""
    if compareceu:
        return agora >= inicio - timedelta(minutes=PRESENCA_ANTES_MIN)
    return agora >= inicio


def taxa(numerador: int, denominador: int) -> float | None:
    """Percentual com 1 casa decimal; None quando não há base de cálculo."""
    if denominador == 0:
        return None
    return round(100 * numerador / denominador, 1)


def absenteismo(presencas: int, faltas: int) -> float | None:
    """RN-08: faltas ÷ (presenças + faltas). Cancelamentos não entram."""
    return taxa(faltas, presencas + faltas)


def primeiro_nome(nome: str) -> str:
    return nome.strip().split()[0] if nome.strip() else ""


def montar_mensagem(nome: str, inicio: datetime, link: str) -> str:
    """RNF-PRIV-01: só primeiro nome, data, hora e unidade — nunca dado clínico."""
    return (
        f"Olá, {primeiro_nome(nome)}! Lembrete da {NOME_UNIDADE}: "
        f"sua consulta é em {inicio:%d/%m} às {inicio:%H:%M}. "
        f"Responda SIM para confirmar ou NÃO para cancelar, ou escreva o que precisar. "
        f"Se preferir, use o link: {link}"
    )


def gerar_vagas(data: str, inicio: str, fim: str, duracao_min: int) -> list[tuple[datetime, datetime]]:
    """RF-002: fatia o período [inicio, fim) em vagas de duracao_min minutos."""
    ini = datetime.fromisoformat(f"{data}T{inicio}")
    lim = datetime.fromisoformat(f"{data}T{fim}")
    passo = timedelta(minutes=duracao_min)
    vagas = []
    while ini + passo <= lim:
        vagas.append((ini, ini + passo))
        ini += passo
    return vagas


RESULTADOS_TAREFA = ("confirmou", "cancelou", "remarcou", "nao_atendeu", "respondido")


def resposta_automatica(acao: str, nome: str, inicio: datetime | None) -> str:
    """Texto devolvido ao paciente pela IA (RNF-PRIV-01: sem dado clínico)."""
    n = primeiro_nome(nome)
    quando = f" de {inicio:%d/%m} às {inicio:%H:%M}" if inicio else ""
    return {
        "CONFIRMOU": f"Obrigado, {n}! Sua consulta{quando} está confirmada. "
                     "Se confirmou por engano, abra Minhas consultas no portal para remarcar ou cancelar, "
                     "ou procure a recepção. O cancelamento exige sua confirmação.",
        "CANCELOU": f"Tudo bem, {n}. Sua consulta{quando} foi cancelada e a vaga vai para quem está esperando. "
                    f"Se foi engano, ligue para a {NOME_UNIDADE}.",
        "TAREFA_REMARCAR": f"Recebemos seu pedido, {n}. A recepção vai entrar em contato para remarcar.",
        "TAREFA_RESPONDER": f"Recebemos sua mensagem, {n}. A recepção vai responder em breve.",
        "ESCLARECER": f"Não ficou claro, {n}. Sua consulta{quando} não foi alterada. Responda \"vou comparecer\", "
                      f"\"não vou\" ou \"remarcar\". A recepção também foi avisada.",
        "SEM_CONSULTA": f"Olá, {n}. Não encontramos consulta futura no seu nome. A recepção vai entrar em contato.",
    }[acao]
