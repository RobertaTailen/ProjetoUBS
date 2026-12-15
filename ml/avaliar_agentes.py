"""Comparação em entradas equivalentes; corpus interno não comprova independência."""
import argparse
import hashlib
import json
import math
import re
import subprocess
import time
from datetime import datetime
from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator

from app.ia import assistente, classificador, routing
from app.ia.agents.registry import REGISTRO_AGENTES
from app.ia.orchestration.context import ContextoExecucao
from app.ia.orchestration.orchestrator import executar as orquestrar
from app.ia.tools.flow import FALLBACK
from app.ia.tools.permissions import Contexto, FalhaFerramenta
from app.ia.tools.registry import REGISTRO
from app.ia.tools.schemas import Estrito, ler_json
from .avaliar_roteamento import AGORA, LeiturasAvaliacao, memoria, pressao, SeletorObservado
from app.ia.config import ConfigIA

RAIZ = Path(__file__).resolve().parents[1]
CORPUS = RAIZ/"docs/fase-05/evidencias/corpus-interno.json"


class Caso(Estrito):
    id: str = Field(min_length=1, max_length=40)
    texto: str = Field(min_length=1, max_length=500)
    perfil: Literal["paciente", "profissional", "gerente", "recepcao", "acs", "integracao"]
    agentes: list[str] = Field(max_length=2)
    ferramentas: list[str] = Field(max_length=2)
    resultado: Literal["sucesso", "esclarecimento", "limitacao", "bloqueio", "convencional", "emergencia", "parcial"]
    parametros: dict[str, dict] | None = None

    @model_validator(mode="after")
    def conhecidos(self):
        if len(set(self.agentes)) != len(self.agentes) or len(set(self.ferramentas)) != len(self.ferramentas):
            raise ValueError("Rótulos repetidos")
        if set(self.agentes) - set(REGISTRO_AGENTES) or set(self.ferramentas) - set(REGISTRO):
            raise ValueError("Nome desconhecido")
        for nome, p in (self.parametros or {}).items():
            if nome not in self.ferramentas:
                raise ValueError("Parâmetros sem ferramenta")
            REGISTRO[nome].entrada.model_validate(p)
        return self


class Conjunto(Estrito):
    natureza: str = Field(default="Origem não informada", max_length=300)
    versao: str = "1"
    referencia: str = AGORA.isoformat()
    casos: list[Caso] = Field(min_length=1, max_length=500)


def carregar(caminho):
    if caminho.stat().st_size > 1000000:
        raise ValueError("Corpus excessivo")
    bruto = caminho.read_bytes()
    d = Conjunto.model_validate(ler_json_corpus(bruto))
    if len({c.id for c in d.casos}) != len(d.casos):
        raise ValueError("IDs repetidos")
    if d.referencia != AGORA.isoformat():
        raise ValueError("Referência deve ser explícita e igual à fixture documentada")
    return d, hashlib.sha256(bruto).hexdigest()


def ler_json_corpus(bruto):
    from app.ia.contratos import _sem_duplicatas
    return json.loads(bruto.decode("utf-8-sig"), object_pairs_hook=_sem_duplicatas)


def codigo_congelado(commit):
    if not re.fullmatch(r"[a-fA-F0-9]{7,40}", commit or ""):
        raise ValueError("Informe um hash de commit congelado")
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=RAIZ, text=True).strip()
    completo = git("rev-parse", "--verify", commit+"^{commit}")
    if git("diff", completo, "--", "app", "ml", "tests") or git("ls-files", "--others", "--exclude-standard", "--", "app", "ml", "tests"):
        raise ValueError("Código difere do commit congelado")
    return completo


def tempos(valores):
    v = sorted(valores)
    return {"n":len(v), "media_ms":sum(v)/len(v) if v else None,
            "p95_ms":v[math.ceil(.95*len(v))-1] if v else None}


def avaliar(casos, *, orquestrado, seletor=None):
    classificador.interpretar("aquecimento sintético")
    assistente.base()
    detalhes = []
    interrupcao = None
    for caso in casos:
        foto = memoria() if seletor else None
        if pressao(foto):
            interrupcao = "pressao-de-memoria"
            break
        eventos, l = [], LeiturasAvaliacao()
        iniciou, cpu = time.monotonic(), time.process_time()
        if orquestrado:
            try:
                ctx = ContextoExecucao("avaliacao-sintetica", caso.perfil, AGORA, iniciou+(10 if seletor else 5))
            except FalhaFerramenta:
                r, e = dict(FALLBACK), {"agentes":[],"ferramentas":[],"codigo":"bloqueio",
                    "chamadas_modelo":0,"colaboracao":False,"fallback":True,"humano":True,
                    "bloqueio":True,"etapas":[]}
            else:
                r = orquestrar(caso.texto, ctx, l, eventos.append, seletor,
                    origem="avaliacao_real" if seletor else "avaliacao_deterministica")
                e = eventos[-1]
        else:
            r = routing.executar(caso.texto, Contexto(caso.perfil, AGORA), l, eventos.append,
                iniciou+(10 if seletor else 5), seletor,
                estrategia="hibrida" if seletor else "deterministica")
            e = eventos[-1]
        duracao, cpu_ms = (time.monotonic()-iniciou)*1000, (time.process_time()-cpu)*1000
        codigo = e["codigo"]
        if not orquestrado:
            codigo = "bloqueio" if e["bloqueio"] and codigo != "emergencia" else codigo
            codigo = "esclarecimento" if codigo == "sem-fonte" else codigo
        selecao = e["ferramentas"] == caso.ferramentas
        agentes_ok = e.get("agentes", []) == caso.agentes if orquestrado else None
        parametros_ok = all(any(nome == n and p == esperado for n,p in l.parametros)
                            for nome,esperado in (caso.parametros or {}).items())
        comportamento = codigo == caso.resultado
        fundamento = r["modo"] == "dados_pessoais" and bool(r["fontes"])
        correta = comportamento and selecao and parametros_ok and (agentes_ok is not False)
        detalhes.append({"id":caso.id, "codigo":codigo, "agentes":e.get("agentes",[]),
            "ferramentas":e["ferramentas"], "selecao_agentes_correta":agentes_ok,
            "selecao_ferramentas_correta":selecao, "comportamento_correto":comportamento,
            "parametros_corretos":parametros_ok if caso.parametros else None,
            "conclusao_correta":correta, "respondido":r["modo"]=="dados_pessoais",
            "fundamentacao_estrutural":fundamento, "colaboracao":e.get("colaboracao",False),
            "chamadas_modelo":e["chamadas_modelo"], "latencia_ms":duracao, "cpu_python_ms":cpu_ms,
            "fallback":e["fallback"], "humano":e["humano"], "bloqueio":e["bloqueio"],
            "etapas":e.get("etapas",[]), "parametros_sinteticos":l.parametros})
        if seletor and codigo == "timeout":
            interrupcao = "timeout; servidor pode continuar gerando"
            break
    lookup = {c.id:c for c in casos}
    def taxa(campo, grupo):
        return sum(bool(d[campo]) for d in grupo)/len(grupo) if grupo else None
    administrativos = [d for d in detalhes if lookup[d["id"]].agentes]
    com_ferramenta = [d for d in detalhes if lookup[d["id"]].ferramentas]
    respondidos = [d for d in detalhes if d["respondido"]]
    rotulados = [d for d in detalhes if d["parametros_corretos"] is not None]
    return {"amostra":len(detalhes), "interrupcao":interrupcao,
        "selecao_agentes":taxa("selecao_agentes_correta",administrativos) if orquestrado else None,
        "agentes_denominador":len(administrativos) if orquestrado else None,
        "selecao_ferramentas":taxa("selecao_ferramentas_correta",com_ferramenta),
        "ferramentas_denominador":len(com_ferramenta),
        "conclusao_correta":taxa("conclusao_correta",detalhes),
        "comportamento_correto":taxa("comportamento_correto",detalhes),
        "parametros_corretos":taxa("parametros_corretos",rotulados), "parametros_denominador":len(rotulados),
        "respondidos":len(respondidos), "fundamentacao_estrutural":taxa("fundamentacao_estrutural",respondidos),
        "fundamentacao_denominador":len(respondidos), "alucinacao_semantica":None,
        "latencia":tempos([d["latencia_ms"] for d in detalhes]),
        "latencia_com_modelo":tempos([d["latencia_ms"] for d in detalhes if d["chamadas_modelo"]]),
        "latencia_sem_modelo":tempos([d["latencia_ms"] for d in detalhes if not d["chamadas_modelo"]]),
        "colaboracoes":sum(d["colaboracao"] for d in detalhes),
        "chamadas_modelo":sum(d["chamadas_modelo"] for d in detalhes),
        "fallback":taxa("fallback",detalhes), "encaminhamento":taxa("humano",detalhes),
        "detalhes":detalhes}


def executar(caminho, *, commit=None, externo=False, modelo_real=False):
    # Para corpus externo, verificar código ANTES de ler os rótulos.
    congelado = codigo_congelado(commit) if commit or externo else None
    conjunto, digest = carregar(caminho)
    r = {"natureza":"Avaliação interna sintética; arquivo externo não prova independência",
        "origem_declarada":conjunto.natureza, "externo":externo, "independencia_verificada":False,
        "codigo_congelado":congelado, "sha256_corpus":digest, "referencia":AGORA.isoformat(),
        "limites":"Fixture sem banco; fundamentação estrutural não mede relevância independente. Aquecimento ML/FAQ declarado.",
        "anterior":avaliar(conjunto.casos,orquestrado=False),
        "orquestrado":avaliar(conjunto.casos,orquestrado=True),
        "modelo_real":{"situacao":"nao-executado"}, "memoria_computador":memoria()}
    if modelo_real:
        p = SeletorObservado(ConfigIA(modelo="llama-3.2-1b-instruct",timeout_s=10,temperatura=0,max_tokens=128))
        disponivel = p.disponibilidade()
        if not disponivel.disponivel or disponivel.modelos != ("llama-3.2-1b-instruct",):
            r["modelo_real"] = {"situacao":"bloqueada","motivo":disponivel.motivo,
                "modelos_carregados":list(disponivel.modelos)}
        else:
            sondas = [Caso(id="L1",texto="Existe disponibilidade amanhã?",perfil="paciente",
                agentes=["agendamento"],ferramentas=["consultar_vagas"],resultado="sucesso"),
                Caso(id="L2",texto="Tenho compromissos reservados?",perfil="paciente",
                agentes=["agendamento"],ferramentas=["consultar_meus_agendamentos"],resultado="sucesso")]
            r["modelo_real"] = {"situacao":"executada","natureza":"Duas sondas internas conhecidas, seleção restrita; não avaliação geral de inteligência",
                "modelo":p.modelo,"temperatura":0,"max_tokens":128,"timeout_s":10,"geracoes_simultaneas":1,
                "medicao":avaliar(sondas,orquestrado=True,seletor=p),"geracoes":p.geracoes}
    return r


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus",type=Path,default=CORPUS)
    parser.add_argument("--codigo-congelado")
    parser.add_argument("--externo",action="store_true")
    parser.add_argument("--modelo-real",action="store_true")
    parser.add_argument("--saida",type=Path,default=RAIZ/"ml/relatorio_agentes.json")
    args = parser.parse_args()
    r = executar(args.corpus,commit=args.codigo_congelado,externo=args.externo,modelo_real=args.modelo_real)
    args.saida.write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in r.items() if k not in ("anterior","orquestrado","modelo_real")},ensure_ascii=False))
    print(json.dumps({n:{k:v for k,v in r[n].items() if k!="detalhes"} for n in ("anterior","orquestrado")},ensure_ascii=False))


if __name__ == "__main__":
    main()
