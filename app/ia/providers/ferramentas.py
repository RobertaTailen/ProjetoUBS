"""Contrato de ferramentas: transporte nativo ou JSON Schema, sem ativação real implícita."""
import json
import re
from datetime import date, timedelta
from typing import Protocol

from ..classificador import normalizar
from ..excecoes import FalhaProvedor
from ..tools.schemas import Plano, RespostaFinal, ler_json
from .base import Geracao
from .lmstudio import LMStudio


class ProvedorFerramentas(Protocol):
    nome: str
    modelo: str
    simulado: bool

    def planejar_ferramentas(self, mensagens, ferramentas, prazo, protocolo="nativo") -> Geracao: ...

    def responder_ferramentas(self, mensagens, resultados, canonica, prazo) -> Geracao: ...


class LMStudioFerramentas(LMStudio):
    simulado = False

    def _solicitar(self, mensagens, prazo, **opcoes):
        estado = self.disponibilidade(prazo=prazo)
        if not estado.disponivel:
            raise FalhaProvedor(estado.motivo)
        corpo = {"model": self.modelo, "messages": mensagens, "temperature": self.config.temperatura,
                 "max_tokens": self.config.max_tokens, "stream": False, **opcoes}
        dados = self._json(self.config.base_url+"/chat/completions", corpo, prazo=prazo)
        try:
            if dados["model"] != self.modelo:
                raise ValueError("Modelo diferente")
            escolha = dados["choices"][0]
            uso = dados.get("usage") or {}
            tokens = (uso.get("prompt_tokens"), uso.get("completion_tokens"))
            if any(t is not None and (type(t) is not int or t < 0) for t in tokens):
                raise ValueError("Tokens inválidos")
            return escolha, tokens
        except (KeyError, IndexError, TypeError, AttributeError, ValueError) as exc:
            raise FalhaProvedor("resposta-invalida") from exc

    @staticmethod
    def _formato(schema, nome):
        return {"type": "json_schema", "json_schema": {"name": nome, "strict": True, "schema": schema}}

    def planejar_ferramentas(self, mensagens, ferramentas, prazo, protocolo="nativo"):
        if protocolo == "estruturado":
            contexto = mensagens + [{"role": "user", "content": json.dumps({"catalogo_permitido": ferramentas})}]
            escolha, tokens = self._solicitar(contexto, prazo,
                response_format=self._formato(Plano.model_json_schema(), "plano_de_leituras"))
            texto = self._conteudo(escolha)
        elif protocolo == "nativo":
            escolha, tokens = self._solicitar(mensagens, prazo, tools=ferramentas,
                                             tool_choice="auto", parallel_tool_calls=False)
            try:
                m = escolha["message"]
                chamadas = m.get("tool_calls") or []
                if not chamadas and escolha["finish_reason"] == "stop":
                    texto = json.dumps({"chamadas": [], "motivo": "esclarecer"})
                else:
                    if (escolha["finish_reason"] != "tool_calls" or not isinstance(chamadas, list)
                            or not 1 <= len(chamadas) <= 2 or m.get("content") not in (None, "")):
                        raise ValueError("Envelope de ferramentas inválido")
                    ids, itens = set(), []
                    for c in chamadas:
                        if (c["type"] != "function" or not isinstance(c["id"], str)
                                or not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", c["id"]) or c["id"] in ids):
                            raise ValueError("Chamada inválida")
                        ids.add(c["id"])
                        itens.append({"nome": c["function"]["name"],
                                      "argumentos": ler_json(c["function"]["arguments"])})
                    texto = json.dumps({"chamadas": itens, "motivo": "consulta"})
            except (KeyError, TypeError, AttributeError, ValueError) as exc:
                raise FalhaProvedor("resposta-invalida") from exc
        else:
            raise FalhaProvedor("protocolo-invalido")
        return Geracao(texto, self.modelo, *tokens)

    def responder_ferramentas(self, mensagens, resultados, canonica, prazo):
        # Segunda etapa é resposta estruturada sem ferramentas: não há loop ou novas chamadas.
        contexto = mensagens + [{"role": "user", "content": json.dumps({
            "resultados_nao_confiaveis": resultados, "resposta_permitida": canonica}, ensure_ascii=False)}]
        escolha, tokens = self._solicitar(contexto, prazo,
            response_format=self._formato(RespostaFinal.model_json_schema(), "resposta_fundamentada"))
        return Geracao(self._conteudo(escolha), self.modelo, *tokens)

    @staticmethod
    def _conteudo(escolha):
        try:
            m = escolha["message"]
            t = m["content"]
            if escolha["finish_reason"] != "stop" or m.get("tool_calls") or not isinstance(t, str) or not 0 < len(t) <= 12000:
                raise ValueError("Resposta inválida")
            return t
        except (KeyError, TypeError, AttributeError, ValueError) as exc:
            raise FalhaProvedor("resposta-invalida") from exc


class SimuladoFerramentas:
    """Roteiro fixo/injetável. Não representa a qualidade de seleção de um LLM."""
    nome, modelo, simulado = "simulado", "roteiro-ferramentas-v1", True

    def __init__(self, plano=None, resposta=None, falha=None):
        self.plano, self.resposta, self.falha = plano, resposta, falha
        self.chamadas, self.contextos = 0, []

    def planejar_ferramentas(self, mensagens, ferramentas, prazo, protocolo="nativo"):
        self.chamadas += 1
        self.contextos.append(mensagens)
        if self.falha:
            raise self.falha
        plano = self.plano if self.plano is not None else roteiro(mensagens)
        texto = plano if isinstance(plano, str) else json.dumps(plano)
        return Geracao(texto, self.modelo, simulado=True)

    def responder_ferramentas(self, mensagens, resultados, canonica, prazo):
        self.chamadas += 1
        self.contextos.append(resultados)
        return Geracao(json.dumps({"resposta": self.resposta if self.resposta is not None else canonica}),
                       self.modelo, simulado=True)


def roteiro(mensagens):
    """Seleção lexical de demonstração, explicitamente simulada e sem métricas de inteligência."""
    dados = json.loads(mensagens[-1]["content"])
    texto = normalizar(dados["dados_nao_confiaveis"]["mensagem"])
    hoje = date.fromisoformat(dados["data_local"])
    datas = re.findall(r"\b\d{4}-\d{2}-\d{2}\b", texto)
    dia = datas[0] if datas else (hoje + timedelta(days=1 if "amanha" in texto else 0)).isoformat()
    nome, argumentos = None, {}
    if re.search(r"\b(?:indicadores?|taxa|faltaram|absenteismo)\b", texto):
        nome, argumentos = "consultar_indicadores", {"inicio": datas[0] if datas else hoje.replace(day=1).isoformat(),
                                                    "fim": datas[1] if len(datas) > 1 else hoje.isoformat()}
    elif "agenda profissional" in texto or "meus atendimentos" in texto:
        nome, argumentos = "consultar_agenda_profissional", {"dia": dia}
    elif "oferta" in texto or "antecipacao" in texto:
        nome = "consultar_ofertas_disponiveis"
    elif "lista de espera" in texto or "aguardando" in texto or "fila" in texto:
        nome = "consultar_lista_espera"
    elif "vaga" in texto or "disponivel" in texto:
        if not datas and "amanha" not in texto and "hoje" not in texto:
            return {"chamadas": [], "motivo": "esclarecer"}
        tipo = "dentista" if "dentista" in texto else "enfermeiro" if "enferm" in texto else "medico" if "medic" in texto else None
        nome, argumentos = "consultar_vagas", {"inicio": dia, "fim": dia, "tipo_profissional": tipo,
                "turno": "manha" if "manha" in texto else "tarde" if "tarde" in texto else "todos"}
    elif "consulta" in texto or "agendamento" in texto:
        nome = "consultar_meus_agendamentos"
    elif any(t in texto for t in ("documento", "funciona", "unidade", "endereco")):
        nome, argumentos = "buscar_conhecimento", {"pergunta": dados["dados_nao_confiaveis"]["mensagem"][:300]}
    return {"chamadas": [{"nome": nome, "argumentos": argumentos}] if nome else [],
            "motivo": "consulta" if nome else "esclarecer"}
