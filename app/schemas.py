"""Contratos de entrada da API (geram o OpenAPI automaticamente)."""
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

TipoProfissional = Literal["medico", "enfermeiro", "dentista"]
Canal = Literal["sms", "whatsapp"]


class PacienteIn(BaseModel):
    cns: str | None = Field(None, pattern=r"^\d{15}$", description="Cartão Nacional de Saúde (15 dígitos)")
    cpf: str | None = Field(None, pattern=r"^\d{11}$", description="CPF só com dígitos")
    nome: str = Field(..., min_length=3, max_length=120)
    telefone: str = Field(..., pattern=r"^\d{10,11}$", description="DDD + número")
    canal: Canal = "whatsapp"
    microarea: str | None = Field(None, max_length=80)

    @field_validator("nome")
    @classmethod
    def nome_com_conteudo(cls, v: str) -> str:
        if len(v.strip()) < 3:
            raise ValueError("Informe o nome")
        return v.strip()

    @field_validator("cns", "cpf")
    @classmethod
    def identificador_plausivel(cls, v: str | None) -> str | None:
        if v and len(set(v)) == 1:
            raise ValueError("Identificador com todos os dígitos iguais")
        return v

    @model_validator(mode="after")
    def exige_identificador(self):
        if not self.cns and not self.cpf:
            raise ValueError("Informe CNS ou CPF (RF-001)")
        return self


class ProfissionalIn(BaseModel):
    nome: str = Field(..., min_length=3, max_length=120)
    tipo: TipoProfissional


class AgendaIn(BaseModel):
    profissional_id: int
    data: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$", examples=["2026-12-15"])
    inicio: str = Field(..., pattern=r"^\d{2}:\d{2}$", examples=["08:00"])
    fim: str = Field(..., pattern=r"^\d{2}:\d{2}$", examples=["12:00"])
    duracao_min: int = Field(20, ge=10, le=120)


class ConsultaIn(BaseModel):
    vaga_id: int
    paciente_id: int
    canal_origem: Literal["recepcao", "remoto"] = "recepcao"


class RespostaLembreteIn(BaseModel):
    acao: Literal["confirmar", "cancelar"]


class PresencaIn(BaseModel):
    compareceu: bool


class ListaEsperaIn(BaseModel):
    paciente_id: int
    tipo_profissional: TipoProfissional
    prioridade: int = Field(3, ge=1, le=3, description="1 = maior prioridade (definida pela eSF)")


class LoginIn(BaseModel):
    login: str = Field(..., min_length=2, max_length=40)
    senha: str = Field(..., min_length=4, max_length=128)



class MensagemRecebidaIn(BaseModel):
    consulta_id: int | None = None
    telefone: str = Field(..., pattern=r"^\d{10,11}$", description="Telefone de quem enviou (DDD + número)")
    texto: str = Field(..., min_length=1, max_length=1000)


class ConclusaoTarefaIn(BaseModel):
    vaga_id: int | None = None
    resultado: Literal["confirmou", "cancelou", "remarcou", "nao_atendeu", "respondido"]
