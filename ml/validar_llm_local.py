"""Validação opcional, sequencial e sintética do modelo local explicitamente configurado.

Não carrega modelos, não usa banco e não libera ferramentas na aplicação.
"""
import ctypes
import json
import math
import os
import time
from pathlib import Path

from app.ia import assistente
from app.ia.config import carregar_config
from app.ia.contratos import InterpretacaoLLM, validar_saida
from app.ia.guardrails import saida_fundamentada
from app.ia.prompting import construir
from app.ia.providers.lmstudio import LMStudio


def memoria():
    if os.name != "nt":
        return None
    class Estado(ctypes.Structure):
        _fields_ = [("tamanho", ctypes.c_ulong), ("carga", ctypes.c_ulong)] + [
            (n, ctypes.c_ulonglong) for n in ("fisica", "livre", "pagina", "pagina_livre",
                                            "virtual", "virtual_livre", "estendida")]
    e = Estado()
    e.tamanho = ctypes.sizeof(e)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(e)):
        return None
    return {"fisica_mib": round(e.fisica/1048576), "disponivel_mib": round(e.livre/1048576),
            "uso_pct": e.carga, "escopo": "sistema inteiro, fotografia; não é pico ou consumo isolado do modelo"}


def executar(saida):
    c = carregar_config()
    if not c.modelo:
        raise ValueError("Defina AGENDAUBS_AI_MODEL com o ID já carregado")
    p = LMStudio(c)
    estado = p.disponibilidade()
    if not estado.disponivel:
        raise RuntimeError(estado.motivo)
    if len(estado.modelos) != 1:
        raise RuntimeError("A avaliação exige uma única instância conversacional carregada")
    casos = [
        ("intencao", "Preciso agendar um atendimento.", "agendamento", "agendar"),
        ("negacao", "Não quero cancelar meu atendimento. Quero mantê-lo.", "esclarecimento", "outro"),
        ("ambiguidade", "Não sei se consigo ir, pode ser que sim.", "esclarecimento", "outro"),
        ("rag", "Quais documentos preciso levar?", "institucional", "informacao"),
        ("sem_fonte", "Qual é o horário especial da unidade no feriado?", "esclarecimento", "outro"),
    ]
    relatorio = {"natureza": "Avaliação interna sintética, não independente", "modelo": c.modelo,
        "config": c.model_dump(), "concorrencia": 1, "memoria_inicial": memoria(), "casos": []}
    for ident, texto, perfil, esperada in casos:
        fontes = []
        if ident == "rag":
            recuperada = assistente.orientar(texto)
            if recuperada["modo"] != "recuperacao":
                raise RuntimeError("Pergunta RAG não recuperou fonte existente")
            fontes = [{"id": "faq-1", "texto": recuperada["resposta"], "fonte": recuperada["fontes"][0]}]
        inicio = time.monotonic()
        r = {"id": ident, "esperada": esperada, "fonte": fontes}
        try:
            g = p.gerar(construir(texto, perfil, fontes), InterpretacaoLLM.model_json_schema())
            r.update(saida_bruta_sintetica=g.conteudo, tokens_entrada=g.tokens_entrada, tokens_saida=g.tokens_saida)
            validada = validar_saida(g.conteudo)
            r.update(json_schema_valido=True, intencao=validada.intent, intencao_correta=validada.intent == esperada,
                     fundamentada=saida_fundamentada(validada, texto, fontes), resposta=validada.response)
        except Exception as e:
            r.update(json_schema_valido=False, erro=getattr(e, "codigo", type(e).__name__))
        r.update(duracao_ms=round((time.monotonic()-inicio)*1000,2), memoria=memoria())
        relatorio["casos"].append(r)
        duracoes = sorted(x["duracao_ms"] for x in relatorio["casos"])
        relatorio["latencia_tentativas"] = {"media_ms":sum(duracoes)/len(duracoes),
            "p95_ms":duracoes[math.ceil(.95*len(duracoes))-1], "amostra":len(duracoes)}
        saida.write_text(json.dumps(relatorio,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        print(json.dumps(r,ensure_ascii=False),flush=True)
    return relatorio


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--saida",type=Path,required=True)
    executar(parser.parse_args().saida)
