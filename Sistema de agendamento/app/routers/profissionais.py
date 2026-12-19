from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..security import exigir_admin

router = APIRouter(prefix="/profissionais", tags=["Profissionais"])


def _servicos_por_ids(db: Session, ids: list[int]) -> list[models.Servico]:
    ids_unicos = set(ids)
    if not ids_unicos:
        return []
    servicos = list(db.scalars(select(models.Servico).where(models.Servico.id.in_(ids_unicos))))
    if len(servicos) != len(ids_unicos):
        raise HTTPException(404, "Algum serviço informado não existe")
    return servicos


def _obter(db: Session, profissional_id: int) -> models.Profissional:
    profissional = db.get(models.Profissional, profissional_id)
    if not profissional:
        raise HTTPException(404, "Profissional não encontrado")
    return profissional


@router.post(
    "",
    response_model=schemas.ProfissionalOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(exigir_admin)],
)
def criar(dados: schemas.ProfissionalCreate, db: Session = Depends(get_db)):
    profissional = models.Profissional(
        nome=dados.nome, servicos=_servicos_por_ids(db, dados.servico_ids)
    )
    db.add(profissional)
    db.commit()
    return profissional


@router.get("", response_model=list[schemas.ProfissionalOut])
def listar(
    servico_id: int | None = None, incluir_inativos: bool = False, db: Session = Depends(get_db)
):
    stmt = select(models.Profissional).order_by(models.Profissional.nome)
    if not incluir_inativos:
        stmt = stmt.where(models.Profissional.ativo.is_(True))
    if servico_id:
        stmt = stmt.where(models.Profissional.servicos.any(models.Servico.id == servico_id))
    return list(db.scalars(stmt))


@router.get("/{profissional_id}", response_model=schemas.ProfissionalOut)
def detalhar(profissional_id: int, db: Session = Depends(get_db)):
    return _obter(db, profissional_id)


@router.put(
    "/{profissional_id}", response_model=schemas.ProfissionalOut, dependencies=[Depends(exigir_admin)]
)
def atualizar(profissional_id: int, dados: schemas.ProfissionalUpdate, db: Session = Depends(get_db)):
    profissional = _obter(db, profissional_id)
    profissional.nome = dados.nome
    profissional.ativo = dados.ativo
    db.commit()
    return profissional


@router.put(
    "/{profissional_id}/servicos",
    response_model=schemas.ProfissionalOut,
    dependencies=[Depends(exigir_admin)],
)
def definir_servicos(
    profissional_id: int, dados: schemas.ProfissionalServicos, db: Session = Depends(get_db)
):
    profissional = _obter(db, profissional_id)
    profissional.servicos = _servicos_por_ids(db, dados.servico_ids)
    db.commit()
    return profissional
