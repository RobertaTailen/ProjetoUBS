"""AU-11: reconhece possível emergência médica ou risco de autoagressão.

Não é triagem nem diagnóstico: serve para NÃO tratar a mensagem como assunto administrativo,
orientar a procurar socorro e avisar a recepção. Combina dois sinais independentes do
classificador de intenção: expressões em português e semelhança com frases de exemplo
(tolera erros de digitação). Na dúvida, prefere avisar.

Canais conferidos em páginas oficiais em 10/12/2026:
- SAMU 192: https://www.gov.br/saude/pt-br/composicao/saes/samu-192
- CVV 188 (apoio emocional): https://cvv.org.br/ e
  https://www.gov.br/saude/pt-br/assuntos/saude-de-a-a-z/s/suicidio-prevencao
"""
import re
from functools import lru_cache


from .guarda import preparar
from .classificador import carregar_exemplos

AUTOAGRESSAO, MEDICA = "autoagressao", "medica"
SEMELHANCA_MINIMA = 0.6
VANTAGEM_MINIMA = 0.1    # sobre a frase administrativa mais parecida

PADROES = {
    AUTOAGRESSAO: re.compile(
        r"\b(?:me (?:matar|mata|matando|ferir|ferindo|cortar|machucar|machucando|enforcar)|su[i]?cid[a-z]*|"
        r"(?:quero|qro|queria|vontade de|pensando em|penso em) (?:morrer|sumir|desaparecer)|"
        r"(?:tirar|acabar com) (?:a )?minha (?:propria )?vida|acabar com tudo|nao (?:quero|aguento) mais viver|"
        r"nao vale (?:a )?pena viver|minha vida nao (?:vale (?:a )?pena|tem (?:mais )?sentido)|"
        r"(?:dormir|deitar).{0,35}(?:nao (?:mais )?|nunca mais )acordar|"
        r"(?:todos|todo mundo).{0,25}melhor sem mim|"
        r"nao vejo (?:mais )?saida (?:para|pra) (?:a )?minha vida|"
        r"melhor se eu (?:morresse|nao existisse))\b"),
    MEDICA: re.compile(   # baseado em "quando chamar" o SAMU
        r"\b(?:passando (?:muito )?mal|desmai[a-z]*|convuls[a-z]*|infart[a-z]*|avc|derrame|inconsciente|"
        r"dor(?:es)? (?:muito )?(?:fortes?|intensas?|insuportave[a-z]*)|dor (?:(?:muito )?forte )?no peito|"
        r"falta de ar|nao (?:consigo|consegue|ta conseguindo|esta conseguindo) respirar|"
        r"nao (?:ta |esta )?(?:respirando|acordando|responde)|sangrando muito|muito sangue|"
        r"sangramento (?:forte|que nao para)|engasg[a-z]*|envenen[a-z]*|veneno|overdose|intoxica[a-z]*|"
        r"afog[a-z]*|choque eletrico|queimadura (?:grave|grande)|acidente|atropel[a-z]*|baleado|esfaquead[a-z]*|"
        r"(?:boca|rosto).{0,25}entort[a-z]*.{0,35}(?:nao fala|fala (?:enrolada|estranha)|nao consegue falar)|"
        r"emergencia|socorro)\b"),
}

EXEMPLOS = {
    AUTOAGRESSAO: ["quero me matar", "vou tirar minha vida", "nao quero mais viver", "penso em suicidio",
                   "tomei remedio demais de proposito", "vontade de me machucar"],
    MEDICA: ["estou passando muito mal", "nao consigo respirar", "dor muito forte no peito",
             "desmaiou e nao responde", "esta tendo uma convulsao", "sangrando muito e nao para"],
}


@lru_cache(maxsize=1)
def _referencias():
    from sklearn.feature_extraction.text import TfidfVectorizer
    rotulos = [c for c, frases in EXEMPLOS.items() for _ in frases]
    risco = [f for frases in EXEMPLOS.values() for f in frases]
    comuns = carregar_exemplos()[0]        # confirmar, cancelar, remarcar e dúvidas: o que NÃO é risco
    vetor = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), preprocessor=preparar)
    vetor.fit(risco + comuns)
    return rotulos, vetor, vetor.transform(risco), vetor.transform(comuns)


def detectar(texto: str) -> str | None:
    """AUTOAGRESSAO, MEDICA ou None. Autoagressão tem prioridade."""
    s = preparar(texto)
    for categoria, padrao in PADROES.items():
        if padrao.search(s):
            return categoria
    rotulos, vetor, risco, comuns = _referencias()
    v = vetor.transform([texto]).T
    semelhanca = (risco @ v).toarray().ravel()
    i = int(semelhanca.argmax())
    administrativa = float((comuns @ v).toarray().max())
    if semelhanca[i] >= SEMELHANCA_MINIMA and semelhanca[i] >= administrativa + VANTAGEM_MINIMA:
        return rotulos[i]
    return None


_AVISO = (" Sua mensagem foi marcada como urgente para a recepção, que só a verá quando consultar a fila."
          " Nenhuma consulta foi alterada.")
ORIENTACAO = {
    AUTOAGRESSAO: "Sinto muito que você esteja passando por isso. Este atendimento automático não substitui um "
                  "profissional. Se há risco agora, ligue 192 (SAMU) ou vá a uma UPA ou pronto-socorro, e não fique "
                  "sem companhia. Para apoio emocional, o CVV atende no 188, de graça, 24 horas.",
    MEDICA: "Este atendimento automático não substitui um profissional e não avalia sintomas. Em uma emergência, "
            "ligue 192 (SAMU) agora ou vá a uma UPA ou pronto-socorro.",
}
NOME_RISCO = {AUTOAGRESSAO: "risco de autoagressão", MEDICA: "emergência de saúde"}


def orientacao(categoria: str, recepcao_avisada: bool = True) -> str:
    if recepcao_avisada:
        return ORIENTACAO[categoria] + _AVISO
    return ORIENTACAO[categoria] + " Atenção: não foi possível avisar a recepção por aqui; ligue para a unidade."
