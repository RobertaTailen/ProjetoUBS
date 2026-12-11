"""Dados não confiáveis do modelo; identidade nunca é um parâmetro de ferramenta."""
import json
from datetime import date, datetime
from typing import Annotated, Literal, TypeVar, Generic

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator

from ..contratos import _sem_duplicatas


def _dia(v: str) -> str:
    if len(v) != 10 or date.fromisoformat(v).isoformat() != v:
        raise ValueError("Data ISO inválida")
    return v


def _instante(v: str) -> str:
    if len(v) != 19 or datetime.fromisoformat(v).isoformat(timespec="seconds") != v:
        raise ValueError("Horário ISO inválido")
    return v


Dia = Annotated[str, AfterValidator(_dia)]
Instante = Annotated[str, AfterValidator(_instante)]
Tipo = Literal["medico", "enfermeiro", "dentista"]
Estado = Literal["AGENDADA", "CONFIRMADA", "CANCELADA", "COMPARECEU", "FALTOU"]


class Estrito(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True, allow_inf_nan=False)


class Limite(Estrito):
    limite: int = Field(10, ge=1, le=10)


class Periodo(Estrito):
    inicio: Dia
    fim: Dia

    @model_validator(mode="after")
    def intervalo(self):
        if not 0 <= (date.fromisoformat(self.fim) - date.fromisoformat(self.inicio)).days <= 30:
            raise ValueError("Período deve conter de 1 a 31 dias")
        return self


class VagasEntrada(Periodo, Limite):
    tipo_profissional: Tipo | None = None
    turno: Literal["manha", "tarde", "todos"] = "todos"
    unidade: Literal["unica"] = "unica"

    @model_validator(mode="after")
    def semana(self):
        if (date.fromisoformat(self.fim) - date.fromisoformat(self.inicio)).days > 6:
            raise ValueError("Até 7 dias por consulta")
        return self


class ConsultasEntrada(Limite):
    situacao: Literal["futuras", "historico"] = "futuras"


class AgendaEntrada(Limite):
    dia: Dia


class ConhecimentoEntrada(Estrito):
    pergunta: str = Field(min_length=1, max_length=300)


class VagaItem(Estrito):
    inicio: Instante
    fim: Instante
    tipo_profissional: Tipo

    @model_validator(mode="after")
    def ordem(self):
        if self.fim <= self.inicio:
            raise ValueError("Intervalo inválido")
        return self


class ConsultaItem(Estrito):
    inicio: Instante
    tipo_profissional: Tipo
    status: Estado


class EsperaItem(Estrito):
    tipo_profissional: Tipo
    status: Literal["AGUARDANDO", "OFERTADO"]


class OfertaItem(Estrito):
    inicio: Instante
    tipo_profissional: Tipo
    expira_em: Instante


class Trecho(Estrito):
    id: str = Field(pattern=r"^faq-[1-5]$")
    texto: str = Field(min_length=1, max_length=2000)
    fonte: str = Field(min_length=1, max_length=300)


T = TypeVar("T")


class Colecao(Estrito, Generic[T]):
    itens: list[T] = Field(max_length=10)
    mais_resultados: bool


class ConhecimentoSaida(Estrito):
    trechos: list[Trecho] = Field(max_length=1)


class IndicadoresSaida(Periodo):
    consultas: int = Field(ge=0)
    presencas: int = Field(ge=0)
    faltas: int = Field(ge=0)
    absenteismo_pct: float | None = Field(ge=0, le=100)

    @model_validator(mode="after")
    def coerente(self):
        if self.presencas + self.faltas > self.consultas:
            raise ValueError("Contagens contraditórias")
        base = self.presencas + self.faltas
        esperado = round(100*self.faltas/base, 1) if base else None
        if self.absenteismo_pct != esperado:
            raise ValueError("Taxa contraditória")
        return self


class Chamada(Estrito):
    nome: str = Field(pattern=r"^[a-z_]{1,64}$")
    argumentos: dict = Field(max_length=8)


class Plano(Estrito):
    chamadas: list[Chamada] = Field(max_length=2)
    motivo: Literal["consulta", "esclarecer", "alteracao", "fora_escopo"]

    @model_validator(mode="after")
    def coerente(self):
        nomes = [c.nome for c in self.chamadas]
        if bool(nomes) != (self.motivo == "consulta") or len(set(nomes)) != len(nomes):
            raise ValueError("Plano contraditório ou repetido")
        return self


class RespostaFinal(Estrito):
    resposta: str = Field(min_length=1, max_length=8000)


def ler_json(texto: str) -> dict:
    if not isinstance(texto, str) or len(texto) > 12000:
        raise ValueError("JSON excessivo")
    try:
        d = json.loads(texto, object_pairs_hook=_sem_duplicatas)
    except (ValueError, RecursionError) as exc:
        raise ValueError("JSON inválido") from exc
    if not isinstance(d, dict):
        raise ValueError("Objeto JSON obrigatório")
    return d
