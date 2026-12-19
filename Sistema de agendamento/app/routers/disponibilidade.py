from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models, schemas, services
from ..database import get_db
from ..security import exigir_admin
from ._comum import obter_oferta

router = APIRouter(prefix="/disponibilidade", tags=["Disponibilidade"])


@router.post(
    "",
    response_model=schemas.DisponibilidadeOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(exigir_admin)],
)
def criar(dados: schemas.DisponibilidadeCreate, db: Session = Depends(get_db)):
    if not db.get(models.Profissional, dados.profissional_id):
        raise HTTPException(404, "Profissional não encontrado")
    if services.janelas_se_sobrepoem(
        db, dados.profissional_id, dados.dia_semana, dados.hora_inicio, dados.hora_fim
    ):
        raise HTTPException(409, "Esta janela se sobrepõe a outra já cadastrada para o profissional")
    janela = models.Disponibilidade(**dados.model_dump())
    db.add(janela)
    db.commit()
    return janela


@router.get("", response_model=list[schemas.DisponibilidadeOut])
def listar(profissional_id: int | None = None, db: Session = Depends(get_db)):
    stmt = select(models.Disponibilidade).order_by(
        models.Disponibilidade.profissional_id,
        models.Disponibilidade.dia_semana,
        models.Disponibilidade.hora_inicio,
    )
    if profissional_id:
        stmt = stmt.where(models.Disponibilidade.profissional_id == profissional_id)
    return list(db.scalars(stmt))


@router.get("/slots", response_model=list[schemas.SlotOut])
def horarios_livres(
    profissional_id: int, servico_id: int, data: date, db: Session = Depends(get_db)
):
    """Horários livres de um profissional para um serviço (a duração vem do serviço)."""
    _, servico = obter_oferta(db, profissional_id, servico_id)
    return [
        schemas.SlotOut(inicio=i, fim=f)
        for i, f in services.gerar_slots(db, profissional_id, data, servico.duracao_minutos)
    ]


@router.delete("/{janela_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(exigir_admin)])
def remover(janela_id: int, db: Session = Depends(get_db)):
    janela = db.get(models.Disponibilidade, janela_id)
    if not janela:
        raise HTTPException(404, "Janela não encontrada")
    db.delete(janela)
    db.commit()
