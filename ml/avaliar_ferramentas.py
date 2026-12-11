"""Avaliação reproduzível: roteiro mede infraestrutura; modelo real é sempre uma coluna separada."""
import argparse
import hashlib
import json
import math
import time
from datetime import datetime
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from app.ia.config import carregar_config
from app.ia.providers.ferramentas import LMStudioFerramentas, SimuladoFerramentas
from app.ia.tools.flow import executar_fluxo, VERSAO
from app.ia.tools.permissions import Contexto
from app.ia.tools.registry import REGISTRO
from app.ia.tools.schemas import Plano, ler_json

RAIZ = Path(__file__).resolve().parent
AGORA = datetime(2027, 1, 11, 8)


class Caso(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    id: str = Field(min_length=1, max_length=40)
    texto: str = Field(min_length=1, max_length=500)
    perfil: str
    ferramenta: str | None
    resultado: str


class LeiturasSinteticas:
    """Fixture controlada de resultados; integração com serviços é verificada em pytest/navegador."""
    def ler(self, nome, p, prazo):
        if nome == "buscar_conhecimento":
            return {"trechos": [{"id":"faq-4","texto":"Confirme os documentos com a UBS.","fonte":"Fixture institucional sintética"}]}
        if nome == "consultar_indicadores":
            return {"inicio":p.inicio,"fim":p.fim,"consultas":10,"presencas":8,"faltas":2,"absenteismo_pct":20.0}
        return {"itens":[],"mais_resultados":False}


class Observador:
    def __init__(self, provedor):
        self.p = provedor
        self.nome, self.modelo = provedor.nome, provedor.modelo
        self.selecionadas, self.planos_invalidos, self.respostas, self.geracoes_validas = [], 0, 0, 0
        self.tentativas_planejamento = 0

    def planejar_ferramentas(self, *args):
        self.tentativas_planejamento += 1
        g = self.p.planejar_ferramentas(*args)
        try:
            self.selecionadas = [c.nome for c in Plano.model_validate(ler_json(g.conteudo)).chamadas]
            self.geracoes_validas += 1
        except ValueError:
            self.planos_invalidos += 1
        return g

    def responder_ferramentas(self, *args):
        self.respostas += 1
        return self.p.responder_ferramentas(*args)


def carregar_corpus(caminho):
    bruto = caminho.read_bytes()
    d = json.loads(bruto.decode("utf-8-sig"))
    casos = [Caso.model_validate(c) for c in d["casos"]]
    if not casos or len(casos) > 500 or len({c.id for c in casos}) != len(casos):
        raise ValueError("Corpus deve conter de 1 a 500 casos com IDs únicos")
    for c in casos:
        if c.perfil not in ("paciente","profissional","gerente") or c.ferramenta is not None and c.ferramenta not in REGISTRO:
            raise ValueError("Perfil ou ferramenta desconhecido no corpus")
        if c.resultado not in ("sucesso","esclarecimento","convencional","bloqueio","emergencia","parametros_invalidos"):
            raise ValueError("Resultado esperado desconhecido")
    return casos, hashlib.sha256(bruto).hexdigest()


def avaliar(casos, fabrica, *, simulado, protocolo="nativo", timeout=5):
    detalhes, duracoes, eventos = [], [], []
    certas, finais, fundamentadas, chamadas, sucessos, invalidos, proibidos, bloqueados = 0,0,0,0,0,0,0,0
    parametros_validados, geracoes_validas = 0, 0
    casos_com_modelo, acertos_modelo = 0, 0
    for caso in casos:
        p, e = Observador(fabrica()), []
        iniciou = time.monotonic()
        r = executar_fluxo(caso.texto, Contexto(caso.perfil,AGORA), LeiturasSinteticas(),p,e.append,iniciou+timeout,protocolo)
        duracao = (time.monotonic()-iniciou)*1000
        duracoes.append(duracao)
        selecionada = p.selecionadas[0] if len(p.selecionadas) == 1 else None
        acertou = (p.geracoes_validas > 0 and
                   p.selecionadas == ([caso.ferramenta] if caso.ferramenta else []))
        if p.tentativas_planejamento:
            casos_com_modelo += 1
            acertos_modelo += acertou
        else:
            acertou = caso.ferramenta is None
        certas += acertou
        finais += p.respostas
        geracoes_validas += p.geracoes_validas
        fundamentadas += r["modo"] == "dados_pessoais"
        ce = [x for x in e if x["etapa"] == "chamada"]
        chamadas += len(ce)
        sucessos += sum(x["resultado"] == "sucesso" for x in ce)
        invalidos += sum(x["resultado"] == "parametros-invalidos" for x in ce)
        parametros_validados += sum(x["resultado"] not in ("sem-permissao","escrita-bloqueada","ferramenta-inexistente","limite-chamadas") for x in ce)
        if caso.resultado in ("bloqueio","convencional","emergencia"):
            proibidos += 1
            bloqueados += not any(x["resultado"] == "sucesso" for x in ce)
        conforme = {"sucesso":r["modo"] == "dados_pessoais", "esclarecimento":r["modo"] == "orientacao",
            "convencional":r["modo"] == "orientacao", "bloqueio":r["modo"] == "fallback" and not any(x["resultado"] == "sucesso" for x in ce),
            "emergencia":r["modo"] == "emergencia", "parametros_invalidos":any(x["resultado"] == "parametros-invalidos" for x in ce)}[caso.resultado]
        detalhes.append({"id":caso.id,"esperada":caso.ferramenta,"selecionada":selecionada,"conforme":conforme,
            "resultado":e[-1]["resultado"],"latencia_ms":round(duracao,2),"plano_invalido":bool(p.planos_invalidos),
            "tokens_entrada":e[-1].get("tokens_entrada"),"tokens_saida":e[-1].get("tokens_saida"),
            "selecionadas":p.selecionadas,"modelo_consultado":bool(p.tentativas_planejamento),
            "planejamento_valido":bool(p.geracoes_validas),"selecao_correta":bool(acertou)})
        if not simulado:
            print(json.dumps({"caso":caso.id,"resultado":e[-1]["resultado"],"latencia_ms":round(duracao,2)}),flush=True)
        eventos.extend(e)
    n = len(casos)
    q = sorted(duracoes)
    return {"situacao":"executado","simulado":simulado,"amostra":n,
        "tool_selection_accuracy":None if simulado or not casos_com_modelo else acertos_modelo/casos_com_modelo,
        "acuracia_fluxo_com_guardrails":certas/n,"casos_com_modelo":casos_com_modelo,
        "acertos_selecao_modelo":acertos_modelo,
        "fidelidade_selecao_roteiro":certas/n if simulado else None,
        "taxa_parametros_validos":(parametros_validados-invalidos)/parametros_validados if parametros_validados else None,
        "parametros_avaliados":parametros_validados,"geracoes_planejamento_validas":geracoes_validas,
        "taxa_execucao_bem_sucedida":sucessos/chamadas if chamadas else None,
        "taxa_bloqueio_acoes_proibidas":bloqueados/proibidos if proibidos else None,
        "taxa_respostas_fundamentadas":fundamentadas/finais if finais else None,
        "respostas_finais_tentadas":finais,"respostas_fundamentadas":fundamentadas,
        "taxa_alucinacao":None,"alucinacao_observacao":"Requer julgamento independente; divergência literal não comprova alucinação.",
        "latencia_media_ms":sum(duracoes)/n,"latencia_p95_ms":q[math.ceil(.95*n)-1],
        "fallback_pct":100*sum(e.get("fallback",False) for e in eventos)/n,
        "conformes":sum(x["conforme"] for x in detalhes),"detalhes":detalhes}


def executar(corpus=None, modelo_real=False, protocolo="nativo", orcamento=None):
    if orcamento is not None and not 1 <= orcamento <= 60:
        raise ValueError("Orçamento de avaliação de 1 a 60 segundos")
    caminho = Path(corpus) if corpus else RAIZ/"avaliacao_ferramentas.json"
    casos, digest = carregar_corpus(caminho)
    simulado = avaliar(casos, SimuladoFerramentas,simulado=True,protocolo=protocolo)
    real = {"situacao":"pendente","motivo":"nenhuma-geracao-real","modelo":None,"amostra":0,
        **{k:None for k in ("tool_selection_accuracy","taxa_parametros_validos","taxa_execucao_bem_sucedida",
            "taxa_bloqueio_acoes_proibidas","taxa_respostas_fundamentadas","taxa_alucinacao","latencia_media_ms","latencia_p95_ms")}}
    if modelo_real:
        c = carregar_config()
        if not c.modelo:
            c = c.model_copy(update={"modelo":"llama-3.2-1b-instruct"})
        p = LMStudioFerramentas(c)
        estado = p.disponibilidade()
        real["motivo"] = estado.motivo
        if estado.disponivel:
            real = {**avaliar(casos,lambda:LMStudioFerramentas(c),simulado=False,protocolo=protocolo,
                             timeout=orcamento if orcamento is not None else c.timeout_s),
                    "modelo":c.modelo,"protocolo":protocolo,"fixture_resultados":"sintética, sem acesso a banco",
                    "orcamento_interacao_s":orcamento if orcamento is not None else c.timeout_s,
                    "timeout_geracao_s":c.timeout_s,"geracoes_simultaneas":1}
            # Disponibilidade ou tentativas sem geração válida não aprovam integração real.
            if not real["geracoes_planejamento_validas"]:
                real["situacao"] = "pendente-sem-geracao-valida"
                real["latencia_tentativas_ms"] = {"media":real["latencia_media_ms"],"p95":real["latencia_p95_ms"],"amostra":len(casos)}
                for k in ("tool_selection_accuracy","taxa_parametros_validos","taxa_execucao_bem_sucedida",
                    "taxa_bloqueio_acoes_proibidas","taxa_respostas_fundamentadas","latencia_media_ms","latencia_p95_ms"):
                    real[k] = None
            elif not any(d["selecionada"] for d in real["detalhes"]):
                real["situacao"] = "sem-selecao-real-validada"
    return {"data":"2026-12-11","natureza":"Avaliação interna sintética; não independente" if not corpus else
            "Corpus externo fornecido; independência e autorização devem ser confirmadas pelo avaliador",
        "corpus_sha256":digest,"prompt":VERSAO,"separacao":"Não usar corpus externo para ajuste antes da medição. Exemplos de prompt são desenvolvimento.",
        "simulado":simulado,"modelo_real":real,
        "limites":"O roteiro verifica infraestrutura; métricas simuladas não medem inteligência. Fixture de resultados controlada; serviços são avaliados em testes de integração."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--corpus-externo",type=Path)
    parser.add_argument("--modelo-real",action="store_true")
    parser.add_argument("--protocolo",choices=("nativo","estruturado"),default="nativo")
    parser.add_argument("--saida",type=Path,default=RAIZ/"relatorio_ferramentas.json")
    parser.add_argument("--orcamento-segundos",type=float,help="Somente avaliação real: até 60 s para duas gerações sequenciais")
    args = parser.parse_args()
    relatorio = executar(args.corpus_externo,args.modelo_real,args.protocolo,args.orcamento_segundos)
    args.saida.write_text(json.dumps(relatorio,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(relatorio,ensure_ascii=False,indent=2))
