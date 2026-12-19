from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models, schemas, services
from ..database import get_db
from ..security import exigir_admin, exigir_login

router = APIRouter(prefix="/bloqueios", tags=["Bloqueios"])


@router.post(
    "",
    response_model=schemas.BloqueioOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(exigir_admin)],
)
def criar(dados: schemas.BloqueioCreate, db: Session = Depends(get_db)):
    """Bloqueia um período (feriado, férias, folga). Sem profissional_id, vale para todos."""
    if dados.profissional_id and not db.get(models.Profissional, dados.profissional_id):
        raise HTTPException(404, "Profissional não encontrado")
    afetados = services.agendamentos_ativos_no_periodo(
        db, dados.profissional_id, dados.inicio, dados.fim
    )
    if afetados:
        raise HTTPException(
            409,
            f"Existem {len(afetados)} agendamento(s) ativo(s) neste período. Cancele-os antes de bloquear.",
        )
    bloqueio = models.Bloqueio(**dados.model_dump())
    db.add(bloqueio)
    db.commit()
    return bloqueio


@router.get("", response_model=list[schemas.BloqueioOut], dependencies=[Depends(exigir_login)])
def listar(profissional_id: int | None = None, db: Session = Depends(get_db)):
    stmt = select(models.Bloqueio).order_by(models.Bloqueio.inicio)
    if profissional_id:
        stmt = stmt.where(models.Bloqueio.profissional_id == profissional_id)
    return list(db.scalars(stmt))


@router.delete("/{bloqueio_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(exigir_admin)])
def remover(bloqueio_id: int, db: Session = Depends(get_db)):
    bloqueio = db.get(models.Bloqueio, bloqueio_id)
    if not bloqueio:
        raise HTTPException(404, "Bloqueio não encontrado")
    db.delete(bloqueio)
    db.commit()
