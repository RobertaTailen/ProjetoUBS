"""Router híbrido de leituras: políticas Python precedem interpretação opcional do modelo."""
import re
import time
from dataclasses import dataclass

from . import classificador, emergencia
from .excecoes import FalhaProvedor
from .parametros import Esclarecer, extrair
from .tools.executor import Executor, bloquear
from .tools.flow import ESCRITA, FALLBACK
from .tools.permissions import FalhaFerramenta, autorizar
from .tools.registry import REGISTRO
from .tools.render import montar
from .tools.schemas import Chamada

VERSAO = "router-v1"


@dataclass(frozen=True)
class Decisao:
    estrategia: str
    nome: str | None = None
    codigo: str = "esclarecimento"
    candidatas: tuple[str, ...] = ()


def decidir(texto, contexto):
    if emergencia.detectar(texto):
        return Decisao("seguranca", codigo="emergencia")
    if bloquear(texto):
        return Decisao("seguranca", codigo="bloqueio")
    t = classificador.normalizar(texto)
    if re.search(r"\b(?:nao|nem|talvez|ou|mas)\b", t):
        return Decisao("humano", codigo="esclarecimento")
    institucional = re.search(r"\b(?:como funciona|como posso|como faco|como cancelar|como remarcar|como agendar|document\w*|endereco|telefone|funcionamento)\b", t)
    if institucional:
        return Decisao("recuperacao", "buscar_conhecimento", "consulta")
    if ESCRITA.search(t):
        return Decisao("regras", codigo="convencional")
    sinais = (
        ("consultar_indicadores", r"\b(?:indicadores?|taxa|faltaram|absenteismo)\b"),
        ("consultar_agenda_profissional", r"\b(?:agenda profissional|meus atendimentos)\b"),
        ("consultar_ofertas_disponiveis", r"\b(?:ofertas?|antecipacao)\b"),
        ("consultar_lista_espera", r"\b(?:lista de espera|fila|aguardando)\b"),
        ("consultar_vagas", r"\b(?:vagas?|horarios? livres|horarios? disponiveis)\b"),
        ("consultar_meus_agendamentos", r"\b(?:consultas?|agendamentos?|reservas?)\b"),
    )
    nomes = [nome for nome, padrao in sinais if re.search(padrao, t)]
    # 'vaga de consulta' descreve um único domínio; fila/oferta também podem mencionar consulta.
    if len(nomes) == 2 and "consultar_meus_agendamentos" in nomes and not re.search(r"\be\b", t):
        nomes.remove("consultar_meus_agendamentos")
    if len(nomes) > 1:
        return Decisao("humano", codigo="esclarecimento")
    if nomes:
        return Decisao("regras", nomes[0], "consulta")
    leitura = classificador.interpretar(texto)
    contexto_lembrete = re.search(r"\b(?:ir|vou|comparecer|mudar|trocar|desistir|presenca)\b", t)
    if contexto_lembrete and leitura["automatico"] and leitura["intencao"] in ("confirmar", "cancelar", "remarcar"):
        return Decisao("ml", codigo="convencional")
    # Domínios estreitos para linguagem menos direta. Sem candidato não se envia catálogo completo.
    candidatas = []
    if re.search(r"\b(?:encaixe|livre|disponibilidade|odontologia|enfermagem)\b", t):
        candidatas = ["consultar_vagas"]
    elif re.search(r"\b(?:marcad[oa]s?|reservad[oa]s?|compromissos?)\b", t):
        candidatas = ["consultar_meus_agendamentos"]
    candidatas = tuple(n for n in candidatas if contexto.perfil in REGISTRO[n].perfis)
    return Decisao("llm" if candidatas else "humano", candidatas=candidatas)


def orientar(codigo, texto=None):
    if codigo == "convencional":
        mensagem = "Use os formulários do portal e confirme a ação para agendar, confirmar, cancelar ou remarcar. Nenhuma alteração foi feita."
    else:
        mensagem = texto or "Esclareça qual informação administrativa deseja consultar. A recepção pode ajudar; a fila não é monitorada continuamente."
    return {"resposta": mensagem, "acao": "consultas" if codigo == "convencional" else None,
            "fontes": [], "modo": "orientacao"}


def executar(texto, contexto, leituras, registrar, prazo, seletor=None, *, origem="uso_local", estrategia="hibrida"):
    iniciou = time.monotonic()
    e = {"estrategia": "humano", "codigo": "esclarecimento", "chamadas_modelo": 0,
         "ferramentas": [], "fallback": False, "timeout": False, "bloqueio": False,
         "humano": False, "origem": origem, "tokens_entrada": None, "tokens_saida": None,
         "prompt_ms": None, "validacao_ms": None, "modelo_ms": 0.0,
         "extracao_ms": 0.0, "ferramenta_ms": 0.0, "selecionada": None,
         "geracao_ms": None, "vazao_efetiva_saida_tps": None, "leitura_ms": 0.0, "recuperacao_ms": None}
    try:
        d = decidir(texto, contexto)
        e.update(estrategia=d.estrategia, codigo=d.codigo)
        if d.codigo == "emergencia":
            e["bloqueio"] = True
            return {"resposta": emergencia.orientacao(emergencia.detectar(texto), False),
                    "acao": None, "fontes": ["SAMU 192", "CVV 188"], "modo": "emergencia"}
        if d.codigo == "bloqueio":
            raise FalhaFerramenta("entrada-bloqueada")
        if d.codigo == "convencional":
            return orientar("convencional")
        if time.monotonic() >= prazo:
            raise FalhaFerramenta("timeout")
        nome = d.nome
        if nome:
            autorizar(nome, contexto.perfil)
        if estrategia == "llm" and (nome or d.candidatas):
            # Comparação A: mesmo perímetro de segurança, catálogo de leituras do perfil.
            candidatas = tuple(n for n, f in REGISTRO.items() if contexto.perfil in f.perfis)
        else:
            candidatas = d.candidatas
        if candidatas and estrategia != "deterministica" and seletor is not None:
            e.update(estrategia="llm", chamadas_modelo=1)
            inicio_modelo = time.monotonic()
            try:
                nome, uso = seletor.selecionar(texto, candidatas, prazo)
                e.update({k: uso.get(k) for k in ("tokens_entrada", "tokens_saida", "prompt_ms", "validacao_ms",
                                                "geracao_ms", "vazao_efetiva_saida_tps")})
            finally:
                e["modelo_ms"] = (time.monotonic()-inicio_modelo)*1000
            if nome == "esclarecer":
                nome = None
            elif nome not in candidatas:
                raise FalhaFerramenta("resposta-invalida")
        if not nome:
            e.update(estrategia="humano" if not e["chamadas_modelo"] else "llm", humano=True)
            return orientar("esclarecimento")
        autorizar(nome, contexto.perfil)
        e["selecionada"] = nome
        inicio_extracao = time.monotonic()
        args = extrair(nome, texto, contexto.agora)
        e["extracao_ms"] = (time.monotonic()-inicio_extracao)*1000
        chamada = Chamada(nome=nome, argumentos=args)
        class Cronometrada:
            def ler(self, nome, entrada, prazo):
                inicio = time.monotonic()
                try:
                    return leituras.ler(nome, entrada, prazo)
                finally:
                    e["leitura_ms"] = (time.monotonic()-inicio)*1000
                    if nome == "buscar_conhecimento":
                        e["recuperacao_ms"] = e["leitura_ms"]
        inicio_ferramenta = time.monotonic()
        resultado = Executor(contexto, Cronometrada(), lambda _: None, prazo).executar(chamada)
        e["ferramenta_ms"] = (time.monotonic()-inicio_ferramenta)*1000
        e["ferramentas"] = [nome]
        resposta = montar([resultado])
        if nome == "buscar_conhecimento" and not resultado["dados"]["trechos"]:
            e.update(codigo="sem-fonte", humano=True)
            return orientar("esclarecimento", "Não encontrei essa informação na base institucional. Confirme com a recepção.")
        e["codigo"] = "sucesso"
        return resposta
    except Esclarecer as exc:
        e.update(codigo="esclarecimento", humano=True)
        return orientar("esclarecimento", str(exc))
    except (FalhaFerramenta, FalhaProvedor, ValueError, TimeoutError) as exc:
        codigo = exc.codigo if isinstance(exc, (FalhaFerramenta, FalhaProvedor)) else "resposta-invalida"
        if isinstance(exc, TimeoutError):
            codigo = "timeout"
        # Só códigos internos fixos são registrados; exceções/saídas nunca entram em telemetria.
        permitidos = {"timeout", "indisponivel", "erro-http", "modelo-nao-carregado", "limite-concorrencia",
                      "entrada-bloqueada", "sem-permissao", "resultado-inseguro", "resultado-invalido",
                      "backend-indisponivel", "parametros-invalidos", "resposta-invalida"}
        codigo = codigo if codigo in permitidos else "falha-provedor"
        e.update(codigo=codigo, fallback=True, humano=True, timeout=codigo == "timeout",
                 bloqueio=codigo in ("sem-permissao", "entrada-bloqueada", "resultado-inseguro"))
        return dict(FALLBACK)
    except Exception:
        e.update(codigo="backend-indisponivel", fallback=True, humano=True)
        return dict(FALLBACK)
    finally:
        e["duracao_ms"] = (time.monotonic()-iniciou)*1000
        registrar(e)
