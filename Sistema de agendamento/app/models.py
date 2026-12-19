from datetime import datetime, time

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Table, Time
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base

STATUS_AGENDADO = "agendado"
STATUS_CANCELADO = "cancelado"

profissional_servico = Table(
    "profissional_servico",
    Base.metadata,
    Column("profissional_id", ForeignKey("profissionais.id"), primary_key=True),
    Column("servico_id", ForeignKey("servicos.id"), primary_key=True),
)


class Usuario(Base):
    """Quem opera o sistema (administrador ou atendente)."""

    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    senha_hash: Mapped[str] = mapped_column(String(255))
    admin: Mapped[bool] = mapped_column(default=False)
    ativo: Mapped[bool] = mapped_column(default=True)


class Cliente(Base):
    __tablename__ = "clientes"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    telefone: Mapped[str | None] = mapped_column(String(30), default=None)
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class Servico(Base):
    __tablename__ = "servicos"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(100))
    duracao_minutos: Mapped[int] = mapped_column(Integer)
    ativo: Mapped[bool] = mapped_column(default=True)


class Profissional(Base):
    __tablename__ = "profissionais"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(120))
    ativo: Mapped[bool] = mapped_column(default=True)
    servicos: Mapped[list[Servico]] = relationship(secondary=profissional_servico, lazy="selectin")


class Disponibilidade(Base):
    """Janela semanal recorrente de um profissional. dia_semana: 0 = segunda ... 6 = domingo."""

    __tablename__ = "disponibilidades"

    id: Mapped[int] = mapped_column(primary_key=True)
    profissional_id: Mapped[int] = mapped_column(ForeignKey("profissionais.id"), index=True)
    dia_semana: Mapped[int] = mapped_column(Integer, index=True)
    hora_inicio: Mapped[time] = mapped_column(Time)
    hora_fim: Mapped[time] = mapped_column(Time)


class Bloqueio(Base):
    """Período indisponível (feriado, férias, folga). Sem profissional = vale para todos."""

    __tablename__ = "bloqueios"

    id: Mapped[int] = mapped_column(primary_key=True)
    profissional_id: Mapped[int | None] = mapped_column(
        ForeignKey("profissionais.id"), index=True, default=None
    )
    inicio: Mapped[datetime] = mapped_column(DateTime, index=True)
    fim: Mapped[datetime] = mapped_column(DateTime)
    motivo: Mapped[str | None] = mapped_column(String(200), default=None)


class Agendamento(Base):
    __tablename__ = "agendamentos"

    id: Mapped[int] = mapped_column(primary_key=True)
    cliente_id: Mapped[int] = mapped_column(ForeignKey("clientes.id"), index=True)
    profissional_id: Mapped[int] = mapped_column(ForeignKey("profissionais.id"), index=True)
    servico_id: Mapped[int] = mapped_column(ForeignKey("servicos.id"))
    inicio: Mapped[datetime] = mapped_column(DateTime, index=True)
    fim: Mapped[datetime] = mapped_column(DateTime)
    status: Mapped[str] = mapped_column(String(20), default=STATUS_AGENDADO)
    observacoes: Mapped[str | None] = mapped_column(String(500), default=None)
    lembrete_enviado_em: Mapped[datetime | None] = mapped_column(DateTime, default=None)
