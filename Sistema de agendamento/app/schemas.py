from datetime import datetime, time

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator


# ---------- Autenticação ----------
class UsuarioCreate(BaseModel):
    nome: str = Field(min_length=2, max_length=120)
    email: EmailStr
    senha: str = Field(min_length=8, max_length=128)
    admin: bool = False


class UsuarioOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    nome: str
    email: EmailStr
    admin: bool


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ---------- Clientes ----------
class ClienteBase(BaseModel):
    nome: str = Field(min_length=2, max_length=120)
    email: EmailStr
    telefone: str | None = Field(default=None, max_length=30)


class ClienteCreate(ClienteBase):
    pass


class ClienteOut(ClienteBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    criado_em: datetime


# ---------- Serviços e profissionais ----------
class ServicoCreate(BaseModel):
    nome: str = Field(min_length=2, max_length=100)
    duracao_minutos: int = Field(gt=0, le=480)


class ServicoUpdate(ServicoCreate):
    ativo: bool = True


class ServicoOut(ServicoCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    ativo: bool


class ProfissionalCreate(BaseModel):
    nome: str = Field(min_length=2, max_length=120)
    servico_ids: list[int] = []


class ProfissionalUpdate(BaseModel):
    nome: str = Field(min_length=2, max_length=120)
    ativo: bool = True


class ProfissionalServicos(BaseModel):
    servico_ids: list[int]


class ProfissionalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    nome: str
    ativo: bool
    servicos: list[ServicoOut]


# ---------- Disponibilidade e bloqueios ----------
class DisponibilidadeCreate(BaseModel):
    profissional_id: int
    dia_semana: int = Field(ge=0, le=6, description="0 = segunda ... 6 = domingo")
    hora_inicio: time
    hora_fim: time

    @model_validator(mode="after")
    def validar_intervalo(self):
        if self.hora_fim <= self.hora_inicio:
            raise ValueError("hora_fim deve ser maior que hora_inicio")
        return self


class DisponibilidadeOut(DisponibilidadeCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int


class SlotOut(BaseModel):
    inicio: datetime
    fim: datetime


class BloqueioCreate(BaseModel):
    profissional_id: int | None = Field(
        default=None, description="Vazio = vale para todos os profissionais (ex.: feriado)"
    )
    inicio: datetime
    fim: datetime
    motivo: str | None = Field(default=None, max_length=200)

    @model_validator(mode="after")
    def validar_intervalo(self):
        if self.fim <= self.inicio:
            raise ValueError("fim deve ser maior que inicio")
        return self


class BloqueioOut(BloqueioCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int


# ---------- Agendamentos ----------
class AgendamentoCreate(BaseModel):
    cliente_id: int
    profissional_id: int
    servico_id: int
    inicio: datetime
    observacoes: str | None = Field(default=None, max_length=500)


class AgendamentoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    cliente_id: int
    profissional_id: int
    servico_id: int
    inicio: datetime
    fim: datetime
    status: str
    observacoes: str | None
    lembrete_enviado_em: datetime | None


class LembretesOut(BaseModel):
    enviados: int
    falhas: int
