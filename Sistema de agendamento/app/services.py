"""Regras de negócio do agendamento (sem dependência de HTTP)."""
from datetime import date, datetime, time, timedelta

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from . import models


def janelas_do_dia(db: Session, profissional_id: int, dia: date) -> list[models.Disponibilidade]:
    stmt = (
        select(models.Disponibilidade)
        .where(
            models.Disponibilidade.profissional_id == profissional_id,
            models.Disponibilidade.dia_semana == dia.weekday(),
        )
        .order_by(models.Disponibilidade.hora_inicio)
    )
    return list(db.scalars(stmt))


def janelas_se_sobrepoem(
    db: Session, profissional_id: int, dia_semana: int, inicio: time, fim: time
) -> bool:
    stmt = select(models.Disponibilidade.id).where(
        models.Disponibilidade.profissional_id == profissional_id,
        models.Disponibilidade.dia_semana == dia_semana,
        models.Disponibilidade.hora_inicio < fim,
        models.Disponibilidade.hora_fim > inicio,
    )
    return db.execute(stmt).first() is not None


def tem_conflito(db: Session, profissional_id: int, inicio: datetime, fim: datetime) -> bool:
    stmt = select(models.Agendamento.id).where(
        models.Agendamento.profissional_id == profissional_id,
        models.Agendamento.status == models.STATUS_AGENDADO,
        models.Agendamento.inicio < fim,
        models.Agendamento.fim > inicio,
    )
    return db.execute(stmt).first() is not None


def esta_bloqueado(db: Session, profissional_id: int, inicio: datetime, fim: datetime) -> bool:
    """Há bloqueio do profissional ou geral (sem profissional) cobrindo o intervalo?"""
    stmt = select(models.Bloqueio.id).where(
        or_(
            models.Bloqueio.profissional_id.is_(None),
            models.Bloqueio.profissional_id == profissional_id,
        ),
        models.Bloqueio.inicio < fim,
        models.Bloqueio.fim > inicio,
    )
    return db.execute(stmt).first() is not None


def agendamentos_ativos_no_periodo(
    db: Session, profissional_id: int | None, inicio: datetime, fim: datetime
) -> list[models.Agendamento]:
    stmt = select(models.Agendamento).where(
        models.Agendamento.status == models.STATUS_AGENDADO,
        models.Agendamento.inicio < fim,
        models.Agendamento.fim > inicio,
    )
    if profissional_id is not None:
        stmt = stmt.where(models.Agendamento.profissional_id == profissional_id)
    return list(db.scalars(stmt))


def dentro_da_disponibilidade(
    db: Session, profissional_id: int, inicio: datetime, fim: datetime
) -> bool:
    if inicio.date() != fim.date():
        return False
    return any(
        j.hora_inicio <= inicio.time() and fim.time() <= j.hora_fim
        for j in janelas_do_dia(db, profissional_id, inicio.date())
    )


def gerar_slots(
    db: Session, profissional_id: int, dia: date, duracao_minutos: int
) -> list[tuple[datetime, datetime]]:
    """Horários livres do dia, a partir do início de cada janela de disponibilidade."""
    passo = timedelta(minutes=duracao_minutos)
    agora = datetime.now()
    slots = []
    for janela in janelas_do_dia(db, profissional_id, dia):
        atual = datetime.combine(dia, janela.hora_inicio)
        limite = datetime.combine(dia, janela.hora_fim)
        while atual + passo <= limite:
            fim = atual + passo
            if (
                atual > agora
                and not tem_conflito(db, profissional_id, atual, fim)
                and not esta_bloqueado(db, profissional_id, atual, fim)
            ):
                slots.append((atual, fim))
            atual = fim
    return slots
