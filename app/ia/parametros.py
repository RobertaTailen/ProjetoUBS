"""Extração conservadora e local. Datas sempre usam referência e fuso explícitos."""
import calendar
import re
from datetime import date, timedelta
from zoneinfo import ZoneInfo

from .classificador import normalizar
from .tools.registry import REGISTRO

FUSO = ZoneInfo("America/Sao_Paulo")


class Esclarecer(ValueError):
    pass


def referencia(agora):
    # O relógio legado retorna hora local sem tzinfo; não usar o fuso do SO implicitamente.
    return (agora.replace(tzinfo=FUSO) if agora.tzinfo is None else agora.astimezone(FUSO)).date()


def periodo(texto, agora):
    t, hoje = normalizar(texto), referencia(agora)
    explicitas = re.findall(r"\b\d{4}-\d{2}-\d{2}\b", t)
    try:
        datas = [date.fromisoformat(d) for d in explicitas]
    except ValueError as exc:
        raise Esclarecer("Informe uma data válida no formato AAAA-MM-DD.") from exc
    relativos = []
    if re.search(r"\bhoje\b", t):
        relativos.append((hoje, hoje))
    if re.search(r"\bamanha\b", t):
        relativos.append((hoje + timedelta(days=1),) * 2)
    if "proxima semana" in t:
        inicio = hoje + timedelta(days=7-hoje.weekday())
        relativos.append((inicio, inicio+timedelta(days=6)))
    if "proximo mes" in t:
        inicio = (hoje.replace(day=28)+timedelta(days=4)).replace(day=1)
        relativos.append((inicio, inicio.replace(day=calendar.monthrange(inicio.year, inicio.month)[1])))
    elif re.search(r"\b(?:neste|deste|do|este) mes\b", t):
        relativos.append((hoje.replace(day=1), hoje))
    dias = ["segunda", "terca", "quarta", "quinta", "sexta", "sabado", "domingo"]
    for i, dia in enumerate(dias):
        if re.search(rf"\b{dia}(?:-feira)?\b", t):
            if not re.search(rf"\bproxim[ao] {dia}", t):
                raise Esclarecer("Informe a data exata ou diga próxima antes do dia da semana.")
            delta = (i-hoje.weekday()) % 7 or 7
            relativos.append((hoje+timedelta(days=delta),) * 2)
    if len(relativos) > 1 or (datas and relativos) or len(datas) > 2:
        raise Esclarecer("Há datas diferentes na solicitação. Informe um único período.")
    if datas:
        intervalo = (datas[0], datas[-1])
    elif relativos:
        intervalo = relativos[0]
    else:
        # Datas parciais e expressões não suportadas não recebem um dia inventado.
        raise Esclarecer("Informe a data ou período desejado no formato AAAA-MM-DD.")
    if intervalo[1] < intervalo[0]:
        raise Esclarecer("O fim do período deve ser igual ou posterior ao início.")
    return tuple(d.isoformat() for d in intervalo)


def extrair(nome, texto, agora):
    t, args = normalizar(texto), {}
    if nome not in ("consultar_vagas", "buscar_conhecimento") and re.search(
            r"\b(?:medic\w*|clinica geral|enferm\w*|dentist\w*|odont\w*|manha|tarde|noite|noturno)\b", t):
        raise Esclarecer("Essa consulta não admite filtro por atendimento ou turno. Use a tela correspondente ou esclareça seu pedido.")
    if nome == "consultar_agenda_profissional" and re.search(r"\b(?:confirmad\w*|cancelad\w*|faltou|compareceu)\b", t):
        raise Esclarecer("Consulte a agenda convencional para filtrar por situação.")
    if nome == "consultar_ofertas_disponiveis" and re.search(r"\b(?:aceitas?|recusadas?|expiradas?|vencidas?)\b", t):
        raise Esclarecer("Este fluxo mostra somente ofertas disponíveis no momento. Consulte o histórico na recepção.")
    if nome in ("consultar_vagas", "consultar_indicadores", "consultar_agenda_profissional"):
        inicio, fim = periodo(texto, agora)
        if nome == "consultar_agenda_profissional":
            if inicio != fim:
                raise Esclarecer("Informe um único dia para a agenda profissional.")
            args = {"dia": inicio}
        else:
            args = {"inicio": inicio, "fim": fim}
        if nome != "consultar_indicadores" and inicio < referencia(agora).isoformat():
            raise Esclarecer("Informe uma data de hoje em diante.")
    if nome == "consultar_vagas":
        tipos = [tipo for tipo, padrao in (("medico", r"\b(?:medic\w*|clinica geral)\b"),
                 ("enfermeiro", r"\benferm\w*\b"), ("dentista", r"\b(?:dentist\w*|odont\w*)\b")) if re.search(padrao, t)]
        manha, tarde = bool(re.search(r"\bmanha\b", t)), bool(re.search(r"\btarde\b", t))
        if len(tipos) > 1 or (manha and tarde):
            raise Esclarecer("Escolha um tipo de atendimento e um turno, ou solicite todos os turnos.")
        args.update(tipo_profissional=tipos[0] if tipos else None,
                    turno="manha" if manha else "tarde" if tarde else "todos")
        if re.search(r"\b(?:noite|noturno|especialista|pediatr\w*|cardiolog\w*)\b", t):
            raise Esclarecer("Esse atendimento ou turno não está disponível neste fluxo. Consulte a recepção.")
    if nome == "consultar_meus_agendamentos":
        if re.search(r"\b(?:confirmad\w*|cancelad\w*|compareci|faltei|hoje|amanha|segunda|terca|quarta|quinta|sexta|sabado|domingo|proxim[ao] mes|proxima semana)\b|\d{4}-\d{2}-\d{2}", t):
            raise Esclarecer("Consulte Minhas consultas para filtrar datas ou situações específicas.")
        args = {"situacao": "historico" if re.search(r"\b(?:historico|anteriores|passadas)\b", t) else "futuras"}
    if nome in ("consultar_lista_espera", "consultar_ofertas_disponiveis") and re.search(r"\d{4}-\d{2}-\d{2}|\b(?:hoje|amanha|proxima semana|proximo mes)\b", t):
        raise Esclarecer("A fila e as ofertas são consultadas no estado atual, sem filtro por data.")
    if nome == "buscar_conhecimento":
        args = {"pergunta": texto[:300]}
    try:
        return REGISTRO[nome].entrada.model_validate(args).model_dump()
    except ValueError as exc:
        raise Esclarecer("Confira o período: vagas aceitam até 7 dias e indicadores até 31 dias.") from exc
