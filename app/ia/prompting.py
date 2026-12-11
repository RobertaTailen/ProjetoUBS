"""Prompts versionados; documentos e mensagem entram em JSON, nunca em role system."""
import json
from functools import lru_cache
from pathlib import Path

PASTA = Path(__file__).with_name("prompts")
TEXTOS = {
    "consultas": "Abra Minhas consultas para conferir o estado e escolher confirmar, cancelar ou remarcar. Nenhuma consulta foi alterada por esta conversa.",
    "agendar": "Escolha o atendimento e o dia no formulário de agendamento. Confira um horário disponível e confirme a escolha.",
    "esclarecer": "Você quer agendar, consultar ou remarcar uma consulta? Use as opções do portal ou procure a recepção. Nenhuma consulta foi alterada.",
    "recepcao": "Procure a recepção para esclarecer sua solicitação. Esta conversa não é monitorada continuamente. Nenhuma consulta foi alterada.",
}


@lru_cache(maxsize=1)
def catalogo():
    return json.loads((PASTA / "perfis-v1.json").read_text(encoding="utf-8"))


def construir(texto: str, perfil: str, fontes: list[dict]) -> list[dict]:
    p = catalogo()[perfil]
    sistema = (PASTA / "sistema-v1.txt").read_text(encoding="utf-8")
    sistema += "\n" + p["instrucao"]
    contexto = {"mensagem_nao_confiavel": texto, "documentos_nao_confiaveis": fontes,
                "textos_permitidos": TEXTOS, "exemplos_sinteticos": p["exemplos"]}
    return [{"role": "system", "content": sistema},
            {"role": "user", "content": json.dumps(contexto, ensure_ascii=False)}]
