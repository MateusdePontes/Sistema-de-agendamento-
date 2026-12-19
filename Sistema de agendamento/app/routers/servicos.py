from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..security import exigir_admin

router = APIRouter(prefix="/servicos", tags=["Serviços"])


@router.post(
    "",
    response_model=schemas.ServicoOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(exigir_admin)],
)
def criar(dados: schemas.ServicoCreate, db: Session = Depends(get_db)):
    servico = models.Servico(**dados.model_dump())
    db.add(servico)
    db.commit()
    return servico


@router.get("", response_model=list[schemas.ServicoOut])
def listar(incluir_inativos: bool = False, db: Session = Depends(get_db)):
    stmt = select(models.Servico).order_by(models.Servico.nome)
    if not incluir_inativos:
        stmt = stmt.where(models.Servico.ativo.is_(True))
    return list(db.scalars(stmt))


@router.put("/{servico_id}", response_model=schemas.ServicoOut, dependencies=[Depends(exigir_admin)])
def atualizar(servico_id: int, dados: schemas.ServicoUpdate, db: Session = Depends(get_db)):
    """Mudar a duração não altera agendamentos já feitos. Para retirar um serviço, use ativo=false."""
    servico = db.get(models.Servico, servico_id)
    if not servico:
        raise HTTPException(404, "Serviço não encontrado")
    for campo, valor in dados.model_dump().items():
        setattr(servico, campo, valor)
    db.commit()
    return servico
