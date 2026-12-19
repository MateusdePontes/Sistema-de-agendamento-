from datetime import date, datetime, time, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models, schemas, services
from ..database import get_db
from ..security import exigir_login
from ._comum import obter_oferta

router = APIRouter(prefix="/agendamentos", tags=["Agendamentos"], dependencies=[Depends(exigir_login)])


@router.post("", response_model=schemas.AgendamentoOut, status_code=status.HTTP_201_CREATED)
def criar(dados: schemas.AgendamentoCreate, db: Session = Depends(get_db)):
    if not db.get(models.Cliente, dados.cliente_id):
        raise HTTPException(404, "Cliente não encontrado")
    profissional, servico = obter_oferta(db, dados.profissional_id, dados.servico_id)

    inicio = dados.inicio
    fim = inicio + timedelta(minutes=servico.duracao_minutos)

    if inicio <= datetime.now():
        raise HTTPException(422, "O horário precisa estar no futuro")
    if not services.dentro_da_disponibilidade(db, profissional.id, inicio, fim):
        raise HTTPException(422, "Horário fora da disponibilidade do profissional")
    if services.esta_bloqueado(db, profissional.id, inicio, fim):
        raise HTTPException(409, "Horário bloqueado (feriado, férias ou folga)")
    if services.tem_conflito(db, profissional.id, inicio, fim):
        raise HTTPException(409, "O profissional já tem um agendamento neste horário")

    agendamento = models.Agendamento(
        cliente_id=dados.cliente_id,
        profissional_id=profissional.id,
        servico_id=servico.id,
        inicio=inicio,
        fim=fim,
        observacoes=dados.observacoes,
    )
    db.add(agendamento)
    db.commit()
    return agendamento


@router.get("", response_model=list[schemas.AgendamentoOut])
def listar(
    data: date | None = None,
    cliente_id: int | None = None,
    profissional_id: int | None = None,
    status_: str | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
):
    stmt = select(models.Agendamento).order_by(models.Agendamento.inicio)
    if data:
        dia_ini = datetime.combine(data, time.min)
        stmt = stmt.where(
            models.Agendamento.inicio >= dia_ini,
            models.Agendamento.inicio < dia_ini + timedelta(days=1),
        )
    if cliente_id:
        stmt = stmt.where(models.Agendamento.cliente_id == cliente_id)
    if profissional_id:
        stmt = stmt.where(models.Agendamento.profissional_id == profissional_id)
    if status_:
        stmt = stmt.where(models.Agendamento.status == status_)
    return list(db.scalars(stmt))


@router.get("/{agendamento_id}", response_model=schemas.AgendamentoOut)
def detalhar(agendamento_id: int, db: Session = Depends(get_db)):
    agendamento = db.get(models.Agendamento, agendamento_id)
    if not agendamento:
        raise HTTPException(404, "Agendamento não encontrado")
    return agendamento


@router.post("/{agendamento_id}/cancelar", response_model=schemas.AgendamentoOut)
def cancelar(agendamento_id: int, db: Session = Depends(get_db)):
    agendamento = db.get(models.Agendamento, agendamento_id)
    if not agendamento:
        raise HTTPException(404, "Agendamento não encontrado")
    if agendamento.status == models.STATUS_CANCELADO:
        raise HTTPException(409, "Agendamento já está cancelado")
    agendamento.status = models.STATUS_CANCELADO
    db.commit()
    return agendamento
