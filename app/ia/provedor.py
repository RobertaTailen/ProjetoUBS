"""Modelo generativo local (LM Studio), opcional e desligado por padrão.

Recebe apenas texto institucional: nunca a mensagem nem a identificação do paciente.
Qualquer falha devolve None e o sistema segue com o texto oficial.
"""
import json
import os
from urllib.request import Request, urlopen

ENDERECO = "http://127.0.0.1:1234/v1/chat/completions"
INSTRUCAO = ("Reescreva o texto institucional em linguagem simples, sem adicionar fatos, instruções clínicas "
             "ou promessas.")


def sugerir_reescrita(texto: str) -> str | None:
    modelo = os.getenv("AGENDAUBS_LLM_MODEL")
    if os.getenv("AGENDAUBS_LLM", "0") != "1" or not modelo:
        return None
    try:
        corpo = {"model": modelo, "messages": [{"role": "system", "content": INSTRUCAO},
                                              {"role": "user", "content": texto}],
                 "temperature": 0, "max_tokens": 180}
        pedido = Request(ENDERECO, data=json.dumps(corpo).encode(), headers={"Content-Type": "application/json"})
        with urlopen(pedido, timeout=5) as resposta:
            return json.load(resposta)["choices"][0]["message"]["content"][:1000]
    except Exception:
        return None
