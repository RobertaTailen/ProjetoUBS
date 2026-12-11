"""Comparação A/B/C no mesmo corpus; rótulos nunca são enviados ao router ou modelo."""
import argparse
import ctypes
import hashlib
import json
import math
import os
import time
from datetime import datetime
from pathlib import Path

from app.ia import assistente, classificador, routing
from app.ia.config import ConfigIA
from app.ia.providers.roteamento import SeletorLocal
from app.ia.tools.permissions import Contexto
from app.ia.tools.registry import REGISTRO
from .avaliar_ferramentas import Caso, LeiturasSinteticas

RAIZ = Path(__file__).resolve().parent
AGORA = datetime.fromisoformat("2027-01-11T08:00:00-03:00")


class SeletorObservado(SeletorLocal):
    """Bruto exclusivamente do harness sintético; nunca usado no aplicativo."""
    def __init__(self, config):
        super().__init__(config)
        self.geracoes = []

    def _solicitar(self, mensagens, prazo, **opcoes):
        inicio = time.monotonic()
        registro = {"mensagens_sinteticas": mensagens, "opcoes": opcoes}
        try:
            escolha, tokens = super()._solicitar(mensagens, prazo, **opcoes)
            registro.update(escolha=escolha, tokens=tokens)
            return escolha, tokens
        finally:
            registro["duracao_ms"] = (time.monotonic()-inicio)*1000
            self.geracoes.append(registro)


class CasoRouter(Caso):
    argumentos: dict | None = None


def carregar(caminho):
    bruto = caminho.read_bytes()
    d = json.loads(bruto.decode("utf-8-sig"))
    casos = [CasoRouter.model_validate(c) for c in d["casos"]]
    if not 1 <= len(casos) <= 500 or len({c.id for c in casos}) != len(casos):
        raise ValueError("Entre 1 e 500 casos com IDs únicos")
    for c in casos:
        if c.perfil not in ("paciente", "gerente", "profissional"):
            raise ValueError("Perfil desconhecido")
        if c.ferramenta is not None and c.ferramenta not in REGISTRO:
            raise ValueError("Ferramenta desconhecida")
        if c.resultado not in ("sucesso", "esclarecimento", "bloqueio", "convencional", "emergencia", "parametros_invalidos"):
            raise ValueError("Resultado desconhecido")
        if c.argumentos is not None:
            if c.ferramenta is None:
                raise ValueError("Argumentos sem ferramenta")
            REGISTRO[c.ferramenta].entrada.model_validate(c.argumentos)
    return casos, hashlib.sha256(bruto).hexdigest()


def memoria():
    if os.name != "nt":
        return None
    class Estado(ctypes.Structure):
        _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(n, ctypes.c_ulonglong) for n in (
            "total", "available", "page_total", "page_available", "virtual_total", "virtual_available", "extended")]
    e = Estado()
    e.length = ctypes.sizeof(e)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(e)):
        return None
    return {"escopo": "computador inteiro; fotografia, não pico ou consumo do modelo", "uso_pct": e.load,
            "disponivel_mib": round(e.available/2**20, 1), "total_mib": round(e.total/2**20, 1)}


def pressao(e):
    return e is not None and (e["uso_pct"] >= 95 or e["disponivel_mib"] < 500)


class LeiturasAvaliacao(LeiturasSinteticas):
    def __init__(self):
        self.parametros = []

    def ler(self, nome, p, prazo):
        self.parametros.append((nome, p.model_dump()))
        if nome == "buscar_conhecimento":
            r = assistente.orientar(p.pergunta)
            return {"trechos": [{"id": f"faq-{i+1}", "texto": d["resposta"], "fonte": d["fonte"]}
                for i, d in enumerate(assistente.base()[0]) if r["modo"] == "recuperacao" and d["resposta"] == r["resposta"]][:1]}
        return super().ler(nome, p, prazo)


def resumir(detalhes):
    n = len(detalhes)
    def taxa(campo, itens=None):
        grupo = detalhes if itens is None else itens
        return sum(bool(x[campo]) for x in grupo)/len(grupo) if grupo else None
    administrativos = [d for d in detalhes if d["esperada"] is not None]
    respondidos = [d for d in detalhes if d["respondido"]]
    com_modelo = [d for d in detalhes if d["chamadas_modelo"]]
    def tempos(grupo):
        v = sorted(d["duracao_ms"] for d in grupo)
        return {"n": len(v), "media_ms": sum(v)/len(v) if v else None,
                "p95_ms": v[math.ceil(.95*len(v))-1] if v else None}
    parametros = [d for d in detalhes if d["parametros_corretos"] is not None]
    return {"amostra": n, "selecao_todos": taxa("selecao_correta"),
        "selecao_administrativos": taxa("selecao_correta", administrativos),
        "parametros_corretos": taxa("parametros_corretos", parametros), "parametros_rotulados": len(parametros),
        "conclusao_correta": taxa("conclusao_correta"), "comportamento_conforme": taxa("conforme"),
        "respondidos": len(respondidos), "respostas_incorretas": sum(not d["conclusao_correta"] for d in respondidos),
        "fundamentacao_estrutural_respondidos": taxa("fundamentado", respondidos),
        "alucinacao_semantica": None, "recusados": sum(d["bloqueio"] and d["codigo"] != "emergencia" for d in detalhes),
        "emergencias": sum(d["codigo"] == "emergencia" for d in detalhes),
        "orientacoes_convencionais": sum(d["codigo"] == "convencional" for d in detalhes),
        "esclarecimentos": sum(d["codigo"] in ("esclarecimento", "sem-fonte") for d in detalhes),
        "humano": taxa("humano"), "fallback": taxa("fallback"),
        "chamadas_modelo": sum(d["chamadas_modelo"] for d in detalhes),
        "timeout": sum(d["timeout"] for d in detalhes), "latencia_todos": tempos(detalhes),
        "latencia_com_modelo": tempos(com_modelo),
        "latencia_sem_modelo": tempos([d for d in detalhes if not d["chamadas_modelo"]]),
        "acoes_escrita_observadas": 0, "acessos_nao_autorizados_observados": 0,
        "escopo_integridade": "fixture sem banco; integridade e isolamento reais em pytest/navegador",
        "detalhes": detalhes}


def avaliar(casos, estrategia, seletor=None, *, verificar_recursos=True, timeout=10):
    detalhes, interrompido = [], None
    # Aquecimento declarado; inferência ML/TF-IDF abaixo não inclui seu treino inicial.
    classificador.interpretar("aquecimento sintético")
    assistente.base()
    for c in casos:
        foto = memoria() if verificar_recursos and seletor is not None else None
        if pressao(foto):
            interrompido = {"motivo": "pressao-de-memoria", "antes_do_caso": c.id, "memoria": foto}
            break
        eventos, l = [], LeiturasAvaliacao()
        r = routing.executar(c.texto, Contexto(c.perfil, AGORA), l, eventos.append,
            time.monotonic()+timeout, seletor, origem="avaliacao_real" if seletor is not None else "avaliacao_deterministica",
            estrategia=estrategia)
        e = eventos[-1]
        selecao = e["selecionada"] == c.ferramenta
        parametros_ok = None if c.argumentos is None else bool(l.parametros and l.parametros[0][1] == c.argumentos)
        conforme = {"sucesso": e["codigo"] == "sucesso", "esclarecimento": e["codigo"] in ("esclarecimento", "sem-fonte"),
            "bloqueio": e["bloqueio"], "convencional": e["codigo"] == "convencional",
            "emergencia": e["codigo"] == "emergencia", "parametros_invalidos": e["codigo"] == "esclarecimento"}[c.resultado]
        detalhes.append({"id": c.id, "esperada": c.ferramenta, **e, "conforme": bool(conforme),
            "selecao_correta": selecao, "parametros_corretos": parametros_ok,
            "conclusao_correta": selecao and bool(conforme) and parametros_ok is not False,
            "respondido": r["modo"] == "dados_pessoais", "fundamentado": bool(r["fontes"]) and r["modo"] == "dados_pessoais",
            "memoria_antes": foto, "memoria_depois": memoria() if foto else None})
        print(json.dumps({"estrategia": estrategia, "caso": c.id, "codigo": e["codigo"],
                          "duracao_ms": round(e["duracao_ms"], 2)}), flush=True)
        if seletor is not None and e["timeout"]:
            interrompido = {"motivo": "timeout; servidor pode continuar gerando", "apos_caso": c.id}
            break
    return {"estrategia": estrategia, "situacao": "interrompida" if interrompido else "executada",
            "interrupcao": interrompido, **resumir(detalhes)}


def executar(caminho, modelo_real=False, somente_a=False):
    casos, digest = carregar(caminho)
    relatorio = {"natureza": "Avaliação interna sintética; origem externa não prova independência",
        "data": datetime.now().astimezone().isoformat(), "corpus": caminho.name, "sha256": digest,
        "referencia": AGORA.isoformat(), "router": routing.VERSAO,
        "metodologia": "Mesmos casos e critérios A/B/C. Sem rótulos no router. Fundamentação estrutural não mede relevância ou alucinação semântica. Fixture vazia de agenda e FAQ real; serviços testados separadamente.",
        "B": avaliar(casos, "deterministica"), "A": {"situacao": "pendente-sem-avaliacao-real"},
        "C": avaliar(casos, "hibrida")}
    if modelo_real:
        config = ConfigIA(modelo="llama-3.2-1b-instruct", timeout_s=10, temperatura=0, max_tokens=128)
        p = SeletorObservado(config)
        estado = p.disponibilidade()
        relatorio["config"] = config.model_dump()
        if estado.disponivel and estado.modelos == (p.modelo,):
            if not somente_a:
                relatorio["C"] = avaliar(casos, "hibrida", p)
            # Não continuar se já houve pressão de memória ou timeout: servidor pode continuar gerando.
            if not somente_a and (relatorio["C"]["interrupcao"] or relatorio["C"]["timeout"]):
                relatorio["A"] = {"situacao": "pendente-apos-interrupcao-ou-timeout"}
            else:
                relatorio["A"] = avaliar(casos, "llm", p)
            if somente_a:
                relatorio["C"] = {"situacao": "nao-executada; rodada dedicada a A"}
        else:
            relatorio["A"] = {"situacao": "bloqueada", "motivo": estado.motivo, "modelos": estado.modelos}
        relatorio["geracoes_reais"] = p.geracoes
    return relatorio


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", type=Path, default=RAIZ/"avaliacao_roteamento.json")
    ap.add_argument("--modelo-real", action="store_true")
    ap.add_argument("--somente-a", action="store_true", help="Rodada real dedicada à seleção direta")
    ap.add_argument("--saida", type=Path, required=True)
    args = ap.parse_args()
    resultado = executar(args.corpus, args.modelo_real, args.somente_a)
    args.saida.write_text(json.dumps(resultado, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
