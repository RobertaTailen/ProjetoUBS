"""AU-02: guarda determinística entre o classificador e a execução da ação.

O classificador (app/ia.py) apenas SUGERE. Esta função, sem banco e sem modelo próprio,
decide o que o backend pode fazer. Ela só restringe ou desvia para ações que não alteram a
consulta; nunca confirma abaixo do limiar do modelo.

Para confirmar presença, a mensagem INTEIRA precisa ser reconhecida como afirmativa (lista
de permissão). Qualquer palavra desconhecida, negação, dúvida, condição ou pergunta mantém
a consulta como está. Na dúvida, quem decide é uma pessoa.
"""
import re
from dataclasses import dataclass

from .classificador import normalizar

VERSAO = "guarda-v2"

CONFIRMAR = "CONFIRMAR"
PEDIR_CANCELAMENTO = "PEDIR_CANCELAMENTO"   # só envia o link; não cancela
REMARCAR = "TAREFA_REMARCAR"
RESPONDER = "TAREFA_RESPONDER"


@dataclass(frozen=True)
class Decisao:
    acao: str
    motivo: str                 # código curto, vai para a auditoria (sem o texto do paciente)
    esclarecer: bool = False    # pedir que o paciente responda de forma inequívoca


ABREVIACOES = {"n": "nao", "naum": "nao", "q": "que", "s": "sim", "ss": "sim", "vo": "vou",
               "td": "tudo", "pf": "por favor", "pfv": "por favor"}

# "não quero cancelar", "não precisa desmarcar", "não vou faltar": recusam OUTRA ação.
# Também a negação depois do verbo ("cancela não"), só quando o "não" encerra a frase:
# em "cancela não vou poder ir" ele pertence ao que vem depois.
_FIM_DE_FRASE = r"(?=$| \|| viu\b| ta\b)"
NEGACAO_DE_OUTRA_ACAO = re.compile(
    r"\bnao (?:e (?:pra|para) |(?:quero|preciso|precisa|vou|irei|pretendo|vai) (?:mais )?)?"
    r"(?:cancelar|cancela|cancele|cancelem|desmarcar|desmarca|desmarque|desmarquem|remarcar|remarca|reagendar|"
    r"mudar|trocar|faltar|deixar de ir)\b(?:(?: o| a)?(?: minha| meu)? (?:horario|data|dia|consulta|nada)\b)?"
    rf"(?: nao{_FIM_DE_FRASE})?|"
    rf"\b(?:cancela|cancele|cancelem|desmarca|desmarque|desmarquem) nao{_FIM_DE_FRASE}")

DUVIDA = re.compile(
    r"\b(?:talvez|acho|nao sei|sei nao|certeza nao|nao tenho certeza|tent[a-z]+|"
    r"se (?:eu )?(?:der|conseguir|puder|sair|nao|cancelar|cancelo|desmarcar|desmarco|faltar)|vou ver|depois|depende|provavelmente|"
    r"pode ser que|quem sabe|ainda nao|nao garanto)\b")

REMARCACAO = re.compile(
    r"\b(?:remarc[a-z]+|remarqu[a-z]+|reagend[a-z]+|adiar|antecipar|adiantar)\b|"
    r"\b(?:mudar|muda|trocar|troca|alterar|transferir|passar)\b.{0,30}"
    r"\b(?:horario|hora|data|dia|semana|mes|tarde|manha|consulta)\b|"
    r"\boutr[oa] (?:horario|dia|data|vaga|hora)\b|\b(?:tem|teria|queria|quero|prefiro) outr[oa]\b")

AUSENCIA = re.compile(
    r"\bnao (?:vou|irei|poderei|posso|consigo|conseguirei|tenho como|estarei|compareco|vai dar)"
    r"(?: mais)?(?: (?:poder|conseguir))?(?: mais)? (?:ir|comparecer|chegar|estar presente)\b|"
    r"\bnao (?:vou|irei|poderei|posso|consigo|compareco)(?: mais)?(?: (?:poder|conseguir))?"
    r"(?=$| \||(?: nao| nesse| hoje| amanha)\b)|"
    r"\bvou nao\b|(?:\b(?:vou|irei) (?:ter que |precisar )?)?"
    r"\b(?:cancelar|cancela|cancele|cancelem|desmarcar|desmarca|desmarque|desist[a-z]+)\b")

SO_NAO = {"nao", "nao nao", "2"}   # o lembrete diz "responda NÃO para cancelar"

PRESENCA = (   # dizem claramente que a pessoa vai
    "confirmo que vou comparecer", "confirmo que estarei presente", "confirmo que estarei la",
    "confirmo que vou", "confirmo que irei", "confirmo minha presenca", "confirmo a presenca",
    "confirmo presenca", "pode deixar que eu vou", "pode contar comigo", "certeza que vou",
    "vou estar presente", "vou estar la", "vou estar ai", "vou comparecer", "irei comparecer",
    "estarei presente", "estarei la", "estarei ai", "estou indo", "to indo", "vou ir", "irei", "vou")
ASSENTIMENTO = (   # concordam, mas dependem do que foi perguntado antes
    "esta tudo certo", "estou confirmando", "claro que sim", "pode confirmar", "confirmadissimo",
    "com certeza", "tudo certo", "confirmando", "confirmado", "confirmada", "combinado", "confirmo",
    "confirma", "ta certo", "positivo", "presente", "beleza", "claro", "certo", "isso", "okay",
    "sim", "blz", "ok", "1")
CORTESIA = (
    "obrigado pelo lembrete", "obrigada pelo lembrete", "no horario marcado", "na data marcada",
    "para a consulta", "pelo lembrete", "na consulta", "a consulta", "minha consulta", "pra consulta",
    "pode deixar", "no horario", "por favor", "boa tarde", "boa noite", "bom dia", "obrigado",
    "obrigada", "brigado", "brigada", "entao", "viu", "obg", "ola", "oi", "ta", "la", "ai", "e")


# Emojis cordiais, tom de pele e seletores. Qualquer outro símbolo conta como palavra desconhecida.
SIMBOLOS_CORDIAIS = re.compile("[🙏😊🙂😀😃😄✅❤👋\U0001F3FB-\U0001F3FF\uFE0F\u200D]")


def preparar(texto: str) -> str:
    """Minúsculas sem acento, abreviações expandidas e ' | ' no lugar da pontuação."""
    s = normalizar(texto).replace("👍", " positivo ")
    s = SIMBOLOS_CORDIAIS.sub(" ", s)
    s = re.sub(r"[.,;:!?\n]+", " | ", s)
    s = re.sub(r"[-()'\"…*_/]+", " ", s)
    s = re.sub(r"[^a-z0-9|\s]+", " simbolo ", s)     # não descartar "👎" de "sim 👎"
    s = re.sub(r"([aeiou])\1+", r"\1", s)            # "siim" -> "sim"
    s = " ".join(ABREVIACOES.get(p, p) for p in s.split())
    s = re.sub(r"\bnum (?=vou|posso|consigo|vai)", "nao ", s)
    return s.strip(" |")


def _consumir(s: str, frases) -> tuple[str, bool]:
    achou = False
    for frase in frases:
        s, n = re.subn(rf"\b{frase}\b", " ", s)
        achou = achou or n > 0
    return s, achou


def _afirmacao(s: str) -> tuple[bool, bool]:
    """(a mensagem inteira é afirmativa?, diz explicitamente que vai?)"""
    resto, explicita = _consumir(s.replace("|", " "), PRESENCA)
    resto, concorda = _consumir(resto, ASSENTIMENTO)
    resto, _ = _consumir(resto, CORTESIA)
    return (explicita or concorda) and not resto.strip(), explicita


def decidir(texto: str, leitura: dict, classificar, aguardando_resposta: bool) -> Decisao:
    """leitura: saída de ia.interpretar(texto). classificar: a mesma função, para reler o trecho
    que sobra depois de retirar "não quero cancelar/remarcar". aguardando_resposta: há uma
    pergunta ou pedido pendente para esta consulta, então um "sim" solto é ambíguo."""
    completo = preparar(texto)
    s, negacoes = NEGACAO_DE_OUTRA_ACAO.subn(" ", completo)
    s = " ".join(s.split()).strip(" |")
    sugestao = leitura["intencao"]

    if REMARCACAO.search(s) or (sugestao == "remarcar" and not negacoes):
        return Decisao(REMARCAR, "pedido-de-remarcacao")
    if DUVIDA.search(s):
        return Decisao(RESPONDER, "duvida-ou-condicao", esclarecer=True)
    if s in SO_NAO or AUSENCIA.search(s):
        if _consumir(AUSENCIA.sub(" ", s), PRESENCA)[1]:
            return Decisao(RESPONDER, "mensagem-contraditoria", esclarecer=True)
        return Decisao(PEDIR_CANCELAMENTO, "ausencia-declarada")
    if "?" in texto:
        return Decisao(RESPONDER, "pergunta")

    afirmativa, explicita = _afirmacao(s)
    if afirmativa:
        if (classificar(s) if negacoes else leitura)["intencao"] != "confirmar":
            return Decisao(RESPONDER, "modelo-sem-confianca", esclarecer=True)
        if aguardando_resposta and not explicita:
            return Decisao(RESPONDER, "sim-sem-contexto", esclarecer=True)
        return Decisao(CONFIRMAR, "presenca-explicita" if explicita else "assentimento")

    tem_afirmacao = _consumir(s, PRESENCA + ASSENTIMENTO)[1]
    if sugestao == "cancelar" and not negacoes and not tem_afirmacao:
        return Decisao(PEDIR_CANCELAMENTO, "sugestao-do-modelo")
    return Decisao(RESPONDER, "mensagem-nao-reconhecida",
                   esclarecer=bool(negacoes) or sugestao in ("confirmar", "cancelar", "incerta"))
